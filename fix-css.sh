#!/bin/bash

echo "===================================="
echo "Fixing CSS/Tailwind Configuration"
echo "===================================="
echo ""

echo "Step 1: Removing node_modules..."
rm -rf node_modules
echo "Done."

echo ""
echo "Step 2: Removing .next build directory..."
rm -rf .next
echo "Done."

echo ""
echo "Step 3: Removing package-lock.json..."
rm -f package-lock.json
echo "Done."

echo ""
echo "Step 4: Installing dependencies..."
npm install
echo "Done."

echo ""
echo "===================================="
echo "Setup Complete!"
echo "Now run: npm run dev"
echo "===================================="

