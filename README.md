# CompressMedia

CompressMedia is a unified tool for media processing, combining image conversion from HEIC/HEIF to JPG, image compression, and video compression into a single utility. This tool unifies the following repositories into a single repo:
1) [CompressPics](https://github.com/nitinkamra1992/CompressPics),
2) [CompressVids](https://github.com/nitinkamra1992/CompressVids), and
3) [heic2jpg](https://github.com/nitinkamra1992/heic2jpg).

## Features
- **Image Conversion**: Automatically converts HEIC/HEIF images to JPG using `heif-convert`.
- **Image Compression**: Compresses images (JPG, PNG, etc.) using `imagemagick`.
- **Video Compression**: Compresses videos using `ffmpeg`.
- **Recursive Processing**: Can process entire directories recursively.
- **Filtering**: Skips files below a minimum size threshold.
- **Smart Copying**: Ignores and directly copies non-media files.

## Dependencies

Ensure the following system tools are installed:
- [ImageMagick](https://imagemagick.org/) (for `convert`)
- [FFmpeg](https://ffmpeg.org/) (for `ffmpeg`)
- [libheif](https://github.com/NeverMendel/heif-convert) (specifically `heif-convert`)

Commands:
```bash
sudo apt update
sudo apt install imagemagick ffmpeg libmediainfo-dev
```

Python dependencies:
```bash
pip install filetype pymediainfo heif-convert
```

## Usage

Basic usage:
```bash
python3 compress_media.py -d <input_directory> -o <output_directory> -v
```

Advanced usage:
```bash
python3 compress_media.py -d <input_directory> -o <output_directory> -v -m <minsize> -heic-quality <heic_quality> -resize <resize> -quality <quality> -vcodec <vcodec> -crf <crf> -s <scale>
```

Example:
```bash
python3 compress_media.py -d ./my_media -o ./compressed_media -v -m 1000000 -heic-quality 90 -resize 50 -quality 50 -vcodec libx265 -crf 24 -s half
```

## Arguments

#### Common
- `-d`, `--data`: Input file or directory.
- `-o`, `--out`: Output file or directory. (Default: Same as input)
- `-m`, `--minsize`: Minimum file size in bytes to compress. Smaller files are copied as-is.
- `-v`, `--verbose`: Enable verbose output.

#### HEIC to JPG Conversion
- `--heic-quality`: Quality for HEIC conversion (0-100, default `90`).

#### Image Compression
- `-resize`: Resize image (e.g. `50` for 50% of original size).
- `-quality`: Quality of converted file (integer in [0, 100]). Default = 50.

#### Video Compression
- `-vcodec`: Video codec (default `libx265`).
- `-crf`: Constant Rate Factor (default `24`).
- `-s`, `--scale`: Scale preset (`same`, `half`, `third`, `quarter`, `fifth`). Default = `half`.
- `-vf`: FFmpeg video filter string (overrides scale preset). Default = `None`.

Note: The tool only processes media files (images and videos). All other unsupported files are copied over directly. Any file smaller than `--minsize` is copied over directly.