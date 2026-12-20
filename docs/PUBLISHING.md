# AXOM LANG PyPI & Release Publishing Guide

Is guide me step-by-step bataya gaya hai ki AXOM LANG ko **GitHub Release** aur **PyPI** par kaise publish karein taaki koi bhi user `pip install axom-lang` se install kar sake.

---

## 1. Local Build Verify Karo

Pehle `build` aur `twine` install karo:

```powershell
python -m pip install --upgrade build twine
```

Ab distribution files (`.whl` aur `.tar.gz`) banao:

```powershell
python -m build
python -m twine check dist/*
```

*(`dist/` me `axom_lang-<version>-py3-none-any.whl` aur `.tar.gz` banenge.)*

---

## 2. TestPyPI Par Pehle Check Karo (Recommended)

```powershell
python -m twine upload --repository testpypi dist/*
pip install --index-url https://test.pypi.org/simple/ axom-lang
axom version
```

---

## 3. Official PyPI Par Publish Karo

### Option A: Manual Upload (`twine`)
```powershell
python -m twine upload dist/*
```

### Option B: Automatic GitHub Actions (Recommended)
Repository me [.github/workflows/publish-pypi.yml](../.github/workflows/publish-pypi.yml) ready hai:
1. PyPI account par **Trusted Publisher** configure karo (`Samarjitkashyp/axom-lang`, workflow: `publish-pypi.yml`).
2. GitHub par naya **Release** (`v1.2.0` ya latest tag) publish karo.
3. GitHub Actions automatically `.whl`/`.tar.gz` build karke PyPI par publish kar dega!

Publish hone ke baad koi bhi user install kar sakta hai:

```bash
pip install axom-lang
axom version
axom naya my-app
```
