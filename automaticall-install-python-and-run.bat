@echo off
chcp 65001 >nul 2>&1
setlocal enabledelayedexpansion

echo ========================================
echo Auto Setup and Run Script
echo ========================================
echo.

REM Di chuyển đến thư mục chứa file .bat
cd /d "%~dp0"
echo Thu muc lam viec: %CD%
echo.

REM Kiểm tra Python
echo [1/3] Dang kiem tra Python...

REM Thử python
python --version >nul 2>&1
if %errorlevel% equ 0 (
    set PYTHON_CMD=python
    goto :python_found
)

REM Thử py
py --version >nul 2>&1
if %errorlevel% equ 0 (
    set PYTHON_CMD=py
    goto :python_found
)

REM Thử python3
python3 --version >nul 2>&1
if %errorlevel% equ 0 (
    set PYTHON_CMD=python3
    goto :python_found
)

REM Không tìm thấy Python
echo [LOI] Khong tim thay Python!
echo.
echo Vui long cai dat Python:
echo 1. Truy cap: https://www.python.org/downloads/
echo 2. Tai va cai dat Python
echo 3. QUAN TRONG: Tick vao o "Add Python to PATH"
echo 4. Sau do chay lai script nay
echo.
pause
exit /b 1

:python_found
echo Python da san sang!
%PYTHON_CMD% --version
echo.

REM Kiểm tra và kích hoạt virtual environment
echo [2/3] Dang kich hoat virtual environment...

if exist "venv\Scripts\activate.bat" (
    echo Tim thay virtual environment
    call venv\Scripts\activate.bat
    echo Da kich hoat virtual environment!
) else (
    echo Khong tim thay venv. Dang tao moi...
    %PYTHON_CMD% -m venv venv
    if %errorlevel% neq 0 (
        echo [LOI] Khong the tao virtual environment!
        pause
        exit /b 1
    )
    call venv\Scripts\activate.bat
    echo Da tao va kich hoat virtual environment!
)
echo.

REM Cài đặt requirements.txt nếu có
if exist "requirements.txt" (
    echo [2.5/3] Dang cai dat cac thu vien tu requirements.txt...
    venv\Scripts\pip.exe install -r requirements.txt
    if %errorlevel% neq 0 (
        echo [CANH BAO] Co loi khi cai dat thu vien!
        echo.
    ) else (
        echo Cai dat thu vien thanh cong!
        echo.
    )
) else (
    echo Khong tim thay requirements.txt, bo qua buoc cai dat thu vien.
    echo.
)

REM Chạy file Python
echo [3/3] Dang chay main.py...

if not exist "main.py" (
    echo [LOI] Khong tim thay file main.py!
    echo Duong dan: %CD%
    echo.
    pause
    exit /b 1
)

REM Sử dụng Python từ trong venv
if exist "venv\Scripts\python.exe" (
    venv\Scripts\python.exe main.py
) else (
    %PYTHON_CMD% main.py
)

if %errorlevel% neq 0 (
    echo.
    echo [LOI] Script Python gap su co!
    echo Ma loi: %errorlevel%
    echo.
) else (
    echo.
    echo Script chay thanh cong!
)

echo.
echo ========================================
echo Hoan tat!
echo ========================================
echo.
pause