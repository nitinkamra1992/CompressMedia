import os
import argparse
import time
import subprocess
import shutil
import filetype
from pymediainfo import MediaInfo


############################# Constants ###############################


ALLOWED_SCALES = {"same": 2, "half": 4, "third": 6, "quarter": 8, "fifth": 10}


############################# Methods ###############################


def vprint(verbose, *args, **kwargs):
    """Prints only if verbose is True."""
    if verbose:
        print(*args, **kwargs)


def args2str(arglist, delimiter=" "):
    """Converts a list of parsed arguments to string."""
    return delimiter.join(arglist)


def is_heic(infile):
    """Checks if a file is a HEIC/HEIF file using its extension."""
    return os.path.isfile(infile) and (
        infile.endswith(".heic")
        or infile.endswith(".heif")
        or infile.endswith(".HEIC")
        or infile.endswith(".HEIF")
    )


def is_video(infile):
    """Checks if a file is a video using pymediainfo."""
    try:
        fileInfo = MediaInfo.parse(infile)
        for track in fileInfo.tracks:
            if track.track_type == "Video":
                return True
    except Exception:
        pass
    return False


def convert_heic_to_jpg(infile, outfile, quality, verbose):
    """Converts HEIC/HEIF file to JPG. Returns the path to the converted JPG."""
    in_pre, in_ext = os.path.splitext(infile)
    assert in_ext.lower() in [".heic", ".heif"]
    out_pre, _ = os.path.splitext(outfile)
    out_ext = ".jpg"
    outdir = os.path.dirname(outfile)

    cmd = f'heif-convert -q {quality} -f jpg -p "{outdir}" -o "{out_pre[len(outdir) + 1:]}" "{infile}"'
    subprocess.run(cmd, shell=True, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    outfile = out_pre + out_ext
    vprint(verbose, f"Converted {infile} into {outfile}")

    return outfile


def compress_image_file(infile, outfile, minsize, verbose, quality, scale):
    """Compresses image file using ImageMagick convert."""
    insize = os.path.getsize(infile)
    # Check if file is smaller than minsize
    if insize <= minsize:
        # Skip compression and copy directly
        if infile != outfile:
            shutil.copy2(src=infile, dst=outfile)
        vprint(verbose, f"Skipped compression for {infile}: Size {insize} <= {minsize}")
    else:
        # Compress image file
        cmd = f'convert "{infile}" -quality {quality}% -scale {scale}% "{outfile}"'
        subprocess.run(cmd, shell=True, check=True)
        vprint(verbose, f"Compressed Image {infile} into {outfile}")


def compress_video_file(infile, outfile, minsize, verbose, vc_args):
    """Compresses video file using ffmpeg."""
    insize = os.path.getsize(infile)
    # Check if file is smaller than minsize
    if insize <= minsize:
        # Skip compression and copy directly
        if infile != outfile:
            shutil.copy2(src=infile, dst=outfile)
        vprint(verbose, f"Skipped compression for {infile}: Size {insize} <= {minsize}")
    else:
        if infile == outfile:
            # Since ffmpeg cannot edit a file in-place, we need to create a temporary file
            temp_infile = os.path.join(os.path.dirname(infile), ".temp.mp4")
            if os.path.exists(temp_infile):
                os.remove(temp_infile)
            shutil.copy2(src=infile, dst=temp_infile)
            os.remove(infile)
        else:
            temp_infile = infile
        # Compress video file
        argstring = " ".join([k + " " + v for k, v in vc_args.items()])
        loglevel = "" if verbose else "-hide_banner -loglevel error"
        cmd = f'ffmpeg {loglevel} -y -i "{temp_infile}" {argstring} "{outfile}"'
        subprocess.run(cmd, shell=True, check=True)
        vprint(verbose, f"Compressed Video {infile} into {outfile}")
        # Remove temporary file
        if infile == outfile and os.path.exists(temp_infile):
            os.remove(temp_infile)


def process_file(
    infile,
    outfile,
    minsize,
    verbose,
    heic_quality,
    image_quality,
    image_scale,
    vc_args,
):
    """Processing logic for a single file."""
    # If outfile not provided, plan to overwrite infile
    if outfile is None:
        outfile = infile
    else:
        # Verify that output path is not a directory
        if os.path.isdir(outfile):
            raise ValueError("Output path must be a file.")

    # Create directory for outfile if it doesn't exist
    os.makedirs(os.path.dirname(outfile), exist_ok=True)

    # Check if file is HEIC or HEIF
    if is_heic(infile):
        # Convert to JPG
        outfile = convert_heic_to_jpg(infile, outfile, heic_quality, verbose)
        # Update infile to be the converted JPG
        working_file = outfile
    else:
        working_file = infile

    # Check if video
    if is_video(working_file):
        # Compress video
        compress_video_file(working_file, outfile, minsize, verbose, vc_args)
    # Check if image
    elif filetype.is_image(working_file):
        # Compress image
        compress_image_file(
            working_file, outfile, minsize, verbose, image_quality, image_scale
        )
    else:
        # Copy other files
        if working_file != outfile:
            vprint(verbose, f"Copying non-media file {working_file} into {outfile}")
            shutil.copy2(src=working_file, dst=outfile, follow_symlinks=True)


def process_directory(
    indir,
    outdir,
    minsize,
    verbose,
    heic_quality,
    image_quality,
    image_scale,
    vc_args,
):
    """Recursively processes directory."""
    # If outdir not provided, use indir
    if outdir is None:
        outdir = indir
    else:
        # Verify that output path is not a file
        if os.path.isfile(outdir):
            raise ValueError("Output path must be a directory.")

        # Verify that outdir is not a subdirectory of indir
        if os.path.commonpath([indir, outdir]) == indir:
            raise ValueError(
                "Output directory cannot be a subdirectory of input directory."
            )

    # Create outdir if it doesn't exist
    os.makedirs(outdir, exist_ok=True)

    # Process each file in indir
    for name in os.listdir(indir):
        inpath = os.path.join(indir, name)
        outpath = os.path.join(outdir, name)

        if os.path.isfile(inpath):
            process_file(
                inpath,
                outpath,
                minsize,
                verbose,
                heic_quality,
                image_quality,
                image_scale,
                vc_args,
            )
        elif os.path.isdir(inpath):
            process_directory(
                inpath,
                outpath,
                minsize,
                verbose,
                heic_quality,
                image_quality,
                image_scale,
                vc_args,
            )


def compress_media(
    data,
    out,
    minsize,
    verbose,
    heic_quality,
    image_quality,
    image_scale,
    vcodec,
    crf,
    video_scale,
    video_filter,
):
    # Start timer
    t_init = time.time()

    # Setup Input
    if not os.path.exists(data):
        raise FileNotFoundError(f"Input file/directory {data} does not exist.")

    # Process video compression args
    vc_args = {
        "-vcodec": vcodec,
        "-crf": crf,
    }
    if video_scale is None:
        if video_filter is not None:
            vc_args["-vf"] = video_filter
        else:
            vc_args["-vf"] = '"scale=trunc(iw/2)*2:trunc(ih/2)*2"'
    else:
        factor = ALLOWED_SCALES.get(video_scale, None)
        if factor is None:
            raise ValueError(f"Invalid scale: {video_scale}")
        vc_args["-vf"] = f'"scale=trunc(iw/{factor})*2:trunc(ih/{factor})*2"'

    # Check if input is file or directory
    if os.path.isfile(data):
        process_file(
            data,
            out,
            minsize,
            verbose,
            heic_quality,
            image_quality,
            image_scale,
            vc_args,
        )
    elif os.path.isdir(data):
        process_directory(
            data,
            out,
            minsize,
            verbose,
            heic_quality,
            image_quality,
            image_scale,
            vc_args,
        )
    else:
        raise ValueError(f"Input {data} is not a file or directory.")

    # End timer
    t_final = time.time()
    return t_final - t_init


############################# Entry Point ###############################


if __name__ == "__main__":
    # Argument parser
    parser = argparse.ArgumentParser(
        description="Unified tool for compressing images/videos while converting HEIC files to JPG."
    )

    # Basic args
    parser.add_argument(
        "-d",
        "--data",
        help="Input file/directory (directories are processed recursively).",
        required=True,
    )
    parser.add_argument(
        "-o",
        "--out",
        help="Output file/directory. Default: Same as input.",
        default=None,
    )
    parser.add_argument(
        "-m",
        "--minsize",
        help="Minimum file size to compress (bytes). Default 1MB.",
        type=int,
        default=1024 * 1024,
    )
    parser.add_argument(
        "-v", "--verbose", help="Increase verbosity.", action="store_true"
    )

    # HEIC args
    heic_args = parser.add_argument_group("HEIC args")
    heic_args.add_argument(
        "--heic_quality",
        help="Quality for HEIC to JPG conversion (0-100). Default 90.",
        type=int,
        default=90,
    )

    # Image args
    image_args = parser.add_argument_group("Image args")
    image_args.add_argument(
        "-iq",
        "--image_quality",
        help="Quality for image compression (0-100). Default 50.",
        type=int,
        default=50,
    )
    image_args.add_argument(
        "-is",
        "--image_scale",
        help="Image downscaling percentage. Default 50.",
        type=int,
        default=50,
    )

    # Video args
    video_args = parser.add_argument_group("Video args")
    video_args.add_argument(
        "-vcodec",
        "--vcodec",
        help="Video codec for ffmpeg (default libx265).",
        type=str,
        default="libx265",
    )
    video_args.add_argument(
        "-crf",
        "--constant_rate_factor",
        help="Contant Rate Factor. Lower CRF values => higher bitrates => higher quality videos. A reasonable range for H.265 codec may be 24 to 30. Default 24.",
        type=str,
        default="24",
    )
    video_args.add_argument(
        "-vs",
        "--video_scale",
        help="Video downscaling factor (overrides --video_filter).",
        choices=ALLOWED_SCALES,
        default="half",
    )
    video_args.add_argument(
        "-vf",
        "--video_filter",
        help="ffmpeg style video filter string.",
        type=str,
        default=None,
    )

    # Parse args
    args = parser.parse_args()

    # Compress media
    t_spent = compress_media(
        args.data,
        args.out,
        args.minsize,
        args.verbose,
        args.heic_quality,
        args.image_quality,
        args.image_scale,
        args.vcodec,
        args.constant_rate_factor,
        args.video_scale,
        args.video_filter,
    )
    print(f"Program finished in {t_spent} secs.")
