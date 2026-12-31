"""Package a clean source release; explicit allowlist, no local reports or caches."""
from pathlib import Path
import hashlib, zipfile, re
ROOT=Path(__file__).resolve().parents[1]
ROOT_FILES={"README.md","README.fa.md","LICENSE","THIRD_PARTY_NOTICES.md","CHANGELOG.md","CONTRIBUTING.md","AGENTS.md","pyproject.toml","MANIFEST.in",".gitignore"}
DIR_EXT={".github":{".yml"},"src":{".py",".json"},"tests":{".py"},"docs":{".md"},"scripts":{".py",".mjs"},"fixtures":{".pdf",".docx",".png",".py",".json"},"examples":{".html",".json",".svg",".csv"}}
def build():
    files=[ROOT/f for f in ROOT_FILES]
    for name,exts in DIR_EXT.items():
        files.extend(p for p in (ROOT/name).rglob("*") if p.is_file() and p.suffix in exts and "__pycache__" not in p.parts)
    files=sorted(set(files),key=lambda p:p.relative_to(ROOT).as_posix())
    assert all(p.is_file() and not p.is_symlink() for p in files)
    version=re.search(r'(?m)^version\s*=\s*"([^"]+)"',(ROOT/"pyproject.toml").read_text()).group(1)
    dest=ROOT/"release"/("v"+version);dest.mkdir(parents=True,exist_ok=True)
    source=dest/f"Scientific-Translation-QA-v{version}-source.zip"
    with zipfile.ZipFile(source,"w",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in files:
            rel=p.relative_to(ROOT).as_posix()
            info=zipfile.ZipInfo("scientific-translation-qa/"+rel,(2000,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            info.external_attr=(0o100644<<16)
            z.writestr(info,p.read_bytes())
    with zipfile.ZipFile(source) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(files)
        for p in files:assert z.read("scientific-translation-qa/"+p.relative_to(ROOT).as_posix())==p.read_bytes()
    term_bank=dest/f"Engineering-Term-Bank-v{version}.csv"
    term_bank.write_bytes((ROOT/"examples/engineering-terms.csv").read_bytes())
    assets=[source,*sorted(dest.glob("*.whl")),term_bank]
    (dest/"SHA256SUMS.txt").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in assets))
    print(f"Packaged {len(files)} source files.")
    for p in assets:print(p.name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
if __name__=="__main__":build()
