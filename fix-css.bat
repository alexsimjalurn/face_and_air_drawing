@echo off
echo ====================================
echo Fixing CSS/Tailwind Configuration
echo ====================================
echo.

echo Step 1: Removing node_modules...
if exist node_modules rmdir /s /q node_modules
echo Done.

echo.
echo Step 2: Removing .next build directory...
if exist .next rmdir /s /q .next
echo Done.

echo.
echo Step 3: Removing package-lock.json...
if exist package-lock.json del package-lock.json
echo Done.

echo.
echo Step 4: Installing dependencies...
call npm install
echo Done.

echo.
echo ====================================
echo Setup Complete!
echo Now run: npm run dev
echo ====================================
pause

