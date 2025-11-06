import { NextRequest, NextResponse } from 'next/server';
import { readFile, readdir } from 'fs/promises';
import { join } from 'path';
import { existsSync } from 'fs';

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ name: string }> }
) {
  try {
    const { name } = await params;
    const imageName = decodeURIComponent(name);
    
    console.log('Image request:', imageName);
    
    // Security: Prevent path traversal
    if (imageName.includes('..') || imageName.includes('/') || imageName.includes('\\')) {
      return NextResponse.json({ error: 'Invalid image name' }, { status: 400 });
    }
    
    // Path to images folder in project root
    // In Next.js, process.cwd() should point to the project root
    const imagesDir = join(process.cwd(), 'images');
    console.log('Images directory:', imagesDir);
    console.log('Directory exists:', existsSync(imagesDir));
    
    // Try different filename variations
    const nameWithoutExt = imageName.replace(/\.(png|jpg|jpeg|gif|webp)$/i, '');
    const extensions = ['.png', '.jpg', '.jpeg', '.PNG', '.JPG', '.JPEG'];
    
    let imagePath = null;
    let finalImageName = imageName;
    
    // First, try exact filename
    const exactPath = join(imagesDir, imageName);
    console.log('Checking exact path:', exactPath);
    if (existsSync(exactPath)) {
      imagePath = exactPath;
      finalImageName = imageName;
      console.log('Found exact match:', imagePath);
    } else {
      // Try variations: name2.png, name.png, Name2.png, etc.
      const variations = [
        `${nameWithoutExt}2.png`,
        `${nameWithoutExt}.png`,
        `${nameWithoutExt.charAt(0).toUpperCase() + nameWithoutExt.slice(1)}2.png`,
        `${nameWithoutExt.charAt(0).toUpperCase() + nameWithoutExt.slice(1)}.png`,
        nameWithoutExt.toLowerCase() + '2.png',
        nameWithoutExt.toLowerCase() + '.png',
      ];
      
      // Also try with different extensions
      for (const variation of variations) {
        for (const ext of extensions) {
          const testPath = join(imagesDir, variation.replace(/\.(png|jpg|jpeg)$/i, ext));
          if (existsSync(testPath)) {
            imagePath = testPath;
            finalImageName = variation.replace(/\.(png|jpg|jpeg)$/i, ext);
            break;
          }
        }
        if (imagePath) break;
      }
    }
    
    // If still not found, try to find any file that contains the name
    if (!imagePath) {
      try {
        const files = await readdir(imagesDir);
        const lowerName = nameWithoutExt.toLowerCase();
        const foundFile = files.find(file => {
          const fileLower = file.toLowerCase();
          return fileLower.includes(lowerName) || lowerName.includes(fileLower.replace(/\.(png|jpg|jpeg|gif|webp)$/i, ''));
        });
        if (foundFile) {
          imagePath = join(imagesDir, foundFile);
          finalImageName = foundFile;
        }
      } catch (dirError) {
        console.error('Error reading images directory:', dirError);
      }
    }
    
    if (!imagePath || !existsSync(imagePath)) {
      console.error('Image not found. Searched in:', imagesDir);
      console.error('Requested image:', imageName);
      return NextResponse.json({ error: 'Image not found' }, { status: 404 });
    }
    
    console.log('Serving image from:', imagePath);
    
    // Read image file
    const imageBuffer = await readFile(imagePath);
    
    // Determine content type based on extension
    const ext = finalImageName.split('.').pop()?.toLowerCase();
    let contentType = 'image/png';
    if (ext === 'jpg' || ext === 'jpeg') contentType = 'image/jpeg';
    else if (ext === 'png') contentType = 'image/png';
    else if (ext === 'gif') contentType = 'image/gif';
    else if (ext === 'webp') contentType = 'image/webp';
    
    // Return image with proper headers
    return new NextResponse(imageBuffer, {
      headers: {
        'Content-Type': contentType,
        'Cache-Control': 'public, max-age=31536000, immutable',
      },
    });
  } catch (error) {
    console.error('Error serving image:', error);
    return NextResponse.json({ error: 'Internal server error' }, { status: 500 });
  }
}

