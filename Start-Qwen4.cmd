@echo off
setlocal
pushd "%~dp0"
if not exist "build\pr-turbo\strata.exe" (
    echo Strata PR-Turbo executable is missing.
    popd
    exit /b 1
)
if not exist "models\strata-iq4xs\qwen4-dflash2-q4-selq4.pack" (
    echo DFlash2 drafter pack is missing.
    popd
    exit /b 1
)
if not exist "models\strata-iq4xs\pack\tokenizer\vocab.json" (
    echo The converted model is missing.
    popd
    exit /b 1
)
if not exist "state" mkdir "state"
if not exist "state\cuda-cache" mkdir "state\cuda-cache"
set "LOCALAPPDATA=%CD%\state"
set "CUDA_CACHE_PATH=%CD%\state\cuda-cache"
set "PYTHONUTF8=1"
python -u Strata\terminal\serve\server.py --engine strata --config strata-qwen4.json --host 127.0.0.1 --port 8095 --offline
set "result=%errorlevel%"
popd
exit /b %result%
