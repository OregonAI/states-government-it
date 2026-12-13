"""Seam: how the semantic index gets into the image (corpus-toolkit#256, issue #83).

The index is built in a first Dockerfile stage from the content the image holds, with the pinned
static model, and the final stage takes ONLY `/embeddings` from it. Queries are encoded by the
shared encoder at run time, so the final image holds neither the model nor `model2vec`.

What these tests catch: a Dockerfile that drops the build stage, copies the model or the build
tree into the serving image, names a toolkit version of its own (a second pin site that the
automated pin PR does not move), or a manifest that disagrees with `corpus.yml`. What they do not
catch: anything docker itself does; the real build is proved by hand (see the PR text).
"""
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
MODEL = "minishlab/potion-retrieval-32M"
REVISION = "6fc8051fab2a1e0ee76689cf08c853792ac285e7"


def logical_lines(text: str) -> list[str]:
    out, cur = [], ""
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        cur += line[:-1].rstrip() + " " if line.endswith("\\") else line
        if not line.endswith("\\"):
            out.append(cur.strip())
            cur = ""
    return out


def stages() -> list[dict]:
    st: list[dict] = []
    for line in logical_lines((ROOT / "Dockerfile").read_text(encoding="utf-8")):
        if line.upper().startswith("FROM "):
            st.append({"from": line, "lines": []})
        else:
            st[-1]["lines"].append(line)
    return st


def test_corpus_yml_names_the_static_model_under_plugins():
    cfg = yaml.safe_load((ROOT / "_meta" / "corpus.yml").read_text(encoding="utf-8"))
    plugins = cfg["plugins"]  # the toolkit reads these keys from `plugins:`, nowhere else
    assert plugins["semantic_backend"] == "model2vec"
    assert plugins["semantic_model"] == MODEL
    assert plugins["semantic_model_revision"] == REVISION


def test_manifest_agrees_with_corpus_yml():
    manifest = json.loads((ROOT / "_meta" / "semantic-model.manifest.json").read_text(encoding="utf-8"))
    cfg = yaml.safe_load((ROOT / "_meta" / "corpus.yml").read_text(encoding="utf-8"))["plugins"]
    assert manifest["model"] == cfg["semantic_model"]
    assert manifest["revision"] == cfg["semantic_model_revision"]
    assert sorted(manifest["files"]) == [
        "config.json", "model.safetensors", "modules.json", "tokenizer.json", "tokenizer_config.json"]
    for name, entry in manifest["files"].items():
        assert re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]), name
        assert entry["size"] > 0, name


def test_the_index_is_built_in_its_own_stage_from_the_pinned_model():
    first = stages()[0]
    assert re.search(r"\bAS embeddings$", first["from"], re.I), first["from"]
    lines = first["lines"]
    assert any(re.search(r"corpus-fetch-semantic-model\b.*--dest /model", l) for l in lines)
    build = [l for l in lines if "corpus-build-semantic-index" in l]
    assert len(build) == 1, build
    assert "--config _meta/corpus.yml" in build[0]
    assert "--model-path /model" in build[0]
    assert "--out /embeddings" in build[0]
    # the model is fetched before the whole tree is copied, so a content change does not refetch it
    fetch_at = next(i for i, l in enumerate(lines) if "corpus-fetch-semantic-model" in l)
    copy_all_at = next(i for i, l in enumerate(lines) if l == "COPY . .")
    assert fetch_at < copy_all_at


def test_the_final_image_takes_only_the_index_from_the_build_stage():
    st = stages()
    assert len(st) == 2
    final = st[-1]["lines"]
    from_build = [l for l in final if re.match(r"COPY\s+--from=", l)]
    assert from_build == ["COPY --from=embeddings /embeddings /embeddings"], from_build
    env = " ".join(l for l in final if l.startswith("ENV "))
    assert "CORPUS_EMBEDDINGS_DIR=/embeddings" in env
    assert "CORPUS_SEMANTIC_DIR=/embeddings" in env
    # neither the model nor the build extra reaches the serving image
    body = "\n".join(final)
    assert "semantic-build" not in body and "model2vec" not in body
    assert not re.search(r"(^|\s)/model(\s|$)", body)


def test_the_build_stage_installs_the_toolkit_from_requirements_txt_not_a_second_pin():
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    code = "\n".join(logical_lines(text))
    # a toolkit tag written in the Dockerfile would be a second pin site the pin PR does not move
    assert not re.search(r"corpus-toolkit@v?\d", code), "the Dockerfile names a toolkit version"
    assert not re.search(r"@v\d+\.\d+", code), "the Dockerfile names a toolkit version"
    build_stage = stages()[0]["lines"]
    assert "COPY requirements.txt ." in build_stage
    install = [l for l in build_stage if "pip install" in l and "semantic-build" in l]
    assert len(install) == 1, install
    assert "requirements.txt" in install[0]
    # the extra is added to the ref requirements.txt carries, so the two stages run the same toolkit
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert re.search(r"^corpus-toolkit\[[^\]]*\] @ git\+\S+@v\d+\.\d+\.\d+\s*$", req, re.M)


def test_the_build_stage_install_line_extracts_the_ref_requirements_txt_holds(tmp_path):
    """Run the shell fragment the Dockerfile uses against the real requirements.txt."""
    import subprocess
    install = next(l for l in stages()[0]["lines"] if "semantic-build" in l and "pip install" in l)
    # replace pip with echo so the resulting requirement is printed, not installed
    probe = install.removeprefix("RUN ").replace("pip install --no-cache-dir", "echo")
    shutil_copy = tmp_path / "requirements.txt"
    shutil_copy.write_text((ROOT / "requirements.txt").read_text(encoding="utf-8"), encoding="utf-8")
    out = subprocess.run(["bash", "-c", probe], cwd=tmp_path, capture_output=True, text=True, check=True).stdout.strip()
    ref = re.search(r"^corpus-toolkit\[[^\]]*\] @ (\S+)$", shutil_copy.read_text(encoding="utf-8"), re.M).group(1)
    assert out == f"corpus-toolkit[semantic-build] @ {ref}", out


def test_gitignore_still_keeps_a_local_index_out_of_git_status():
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "_meta/embeddings/" in [ln.strip() for ln in ignored]
