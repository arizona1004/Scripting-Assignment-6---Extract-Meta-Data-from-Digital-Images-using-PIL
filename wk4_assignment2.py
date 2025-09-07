'''
EXIF Data Acquistion Example
'''

'''
Using this script provide as a baseline.
Expand the script as follows:

1) Allow the user to enter a path to a directory containing jpeg files.
2) Using that path, process all the .jpg files contained in that folder  (use theimages set of images)
3) Extract the GPS Coordinates for each jpg (if they exist) and then map the coordinates

NOTE: There are several ways to do this, however, the easiest method would be to use the MapMaker App, at https;//mapmakerapp.com/
      you can either manually enter the lat/lon values your script generates or you can place your results in a CSV file and upload
      the data to the map.

'''
"""
Assignment 6 - Extract Meta Data from Digital Images using PIL 
Date: 2025-09-07
Name: wontae Kim


What this script does:
  1) Ask user for a folder path
  2) Scan top-level .jpg/.jpeg files
  3) Read EXIF; extract GPS via GPS IFD (0x8825)
  4) Convert to decimal degrees
  5) Save CSV with headers 'lat' and 'lng' (Map Maker ready)
"""

import os
import csv
from datetime import datetime
from PIL import Image, ExifTags  # pip install pillow

# -------- helpers --------

def read_exif_and_gps(path):
    """Open image and return (exif_map, gps_map)."""
    exif_map, gps_map = {}, {}
    try:
        with Image.open(path) as im:
            exif_obj = im.getexif()
            if exif_obj:
                exif_map = {ExifTags.TAGS.get(k, k): v for k, v in exif_obj.items()}

                # GPS IFD == 0x8825 (34853)
                try:
                    gps_ifd = exif_obj.get_ifd(0x8825)  # <-- correct way to read GPS block
                except Exception:
                    gps_ifd = {}

                # fallback for very old Pillow
                if not gps_ifd:
                    try:
                        exif2 = im._getexif()
                        if exif2 and 34853 in exif2:
                            gps_ifd = exif2[34853]
                    except Exception:
                        gps_ifd = {}

                if gps_ifd:
                    gps_map = {ExifTags.GPSTAGS.get(k, k): v for k, v in gps_ifd.items()}
    except Exception:
        pass
    return exif_map, gps_map


def _to_float(x):
    """Convert IFDRational/tuple/number -> float; return None on failure."""
    try:
        # IFDRational is float-castable
        return float(x)
    except Exception:
        try:
            n, d = x
            return float(n) / float(d) if d else None
        except Exception:
            return None


def _dms_to_deg(dms):
    """(deg, min, sec) -> decimal degrees or None."""
    if not dms or len(dms) != 3:
        return None
    d = _to_float(dms[0]); m = _to_float(dms[1]); s = _to_float(dms[2])
    if None in (d, m, s):
        return None
    return d + m/60.0 + s/3600.0


def gps_to_latlon(gps):
    """GPS EXIF dict -> (lat, lon) floats or (None, None)."""
    if not gps:
        return None, None

    lat = _dms_to_deg(gps.get("GPSLatitude"))
    lon = _dms_to_deg(gps.get("GPSLongitude"))
    if lat is None or lon is None:
        return None, None

    lat_ref = gps.get("GPSLatitudeRef", "N")
    lon_ref = gps.get("GPSLongitudeRef", "E")
    if isinstance(lat_ref, bytes): lat_ref = lat_ref.decode(errors="ignore")
    if isinstance(lon_ref, bytes): lon_ref = lon_ref.decode(errors="ignore")

    if str(lat_ref).upper().startswith("S"):
        lat = -lat
    if str(lon_ref).upper().startswith("W"):
        lon = -lon
    return lat, lon


def fmt6(x):
    """Format float with 6 decimals or 'NA'."""
    return f"{x:.6f}" if isinstance(x, float) else "NA"


# -------- main --------

def main():
    print("\nEXIF GPS Mapper")
    print("Started:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    folder = input("Enter folder path containing JPG images: ").strip().strip('"')
    if not os.path.isdir(folder):
        print("ERROR: Not a valid directory.")
        return

    images = [f for f in os.listdir(folder)
              if os.path.isfile(os.path.join(folder, f))
              and f.lower().endswith((".jpg", ".jpeg"))]

    if not images:
        print("No .jpg/.jpeg files found.")
        return

    rows = []  # [file, lat, lng, timestamp, make, model]
    for name in sorted(images):
        path = os.path.join(folder, name)

        exif_map, gps_map = read_exif_and_gps(path)
        ts    = exif_map.get("DateTimeOriginal", "NA")
        make  = exif_map.get("Make", "NA")
        model = exif_map.get("Model", "NA")

        lat, lon = gps_to_latlon(gps_map)
        rows.append([path, fmt6(lat), fmt6(lon), ts, make, model])

    # Save 2 CSVs: (1) ALL, (2) For Map Maker(mappable)
    csv_all = os.path.join(folder, "exif_results_all.csv")
    with open(csv_all, "w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(["file", "lat", "lng", "timestamp", "make", "model"])
        w.writerows(rows)

    def is_float(s):
        try:
            float(s); return True
        except:
            return False

    mappable = [r for r in rows if is_float(r[1]) and is_float(r[2])]
    csv_map = os.path.join(folder, "exif_results_mappable.csv")
    with open(csv_map, "w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(["file", "lat", "lng", "timestamp", "make", "model"])
        w.writerows(mappable)

    print(f"\nProcessed: {len(rows)} files  |  With GPS: {len(mappable)}")
    print(f"Saved CSV (all): {csv_all}")
    print(f"Saved CSV (map): {csv_map}")
    print("Done.")

if __name__ == "__main__":
    main()
