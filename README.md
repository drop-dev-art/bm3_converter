BM3 converter
=============

BM3 converter is a command line tool to convert BM3 files to GLTF files (glTF 2.0).

BM3 converter can also be used as a blender plugin to directly import BM3 files into blender.

LICENSE and and other information is included at the end of the source files.

Usage
=====

### Command line - convert BM3 to gltf

Clone this repository and run `./bm3_to_gltf.py`, it has no external dependencies besides python3.

```
usage: bm3_to_gltf.py [-h] [-d] [-o OUTPUT] [-f] [-i] [-e] bm3_zipfile

Convert BM3 file to glTF file

positional arguments:
  bm3_zipfile

options:
  -h, --help            show this help message and exit
  -d, --directory       process a directory with unzip BM3 file instead of BM3 file
  -o OUTPUT, --output OUTPUT
                        name of the output glTF file, default to original_filename.glTF
  -f, --force           Force overwrite the output file if it already exists
  -i, --info            Print info messages, such overall dimensions
  -e, --extract-images  Extract images (default behaviour is to bundle images inside the glTF file).With bundled images Blender might have problems re-exporting as OBJ/MTL (textured lost), having images externally solves this
```

#### Example use:

##### Linux BM3 converter:

1) Clone this repository
2) `./bm3_to_gltf.py -e -i your_file.BM3`

##### OS X BM3 converter

1) Clone this repository
2) `./bm3_to_gltf.py -e -i your_file.BM3`

##### Windows BM3 converter:

1) Install Python
2) Clone this repository
3) `python3 bm3_to_gltf.py -e -i your_file.BM3`


### Blender plugin

Download the file `aicodegen_ng_bm3_converter-1.0.0.zip` from this repository and load it into your blender as a plugin.

1) Edit-\>Preferences (Ctrl-,)
2) Click "Get Extensions", click at the down arrow in the very top right corner and then click "Install from Disk..."
3) Select the zip file `aicodegen_ng_bm3_converter-1.0.0.zip`
4) Now simply use File-\>Import-\>BM3 files (.BM3) to import all your BM3 files to blender


### Blender 4.0

![avif](blender4.avif)

### Blender 5.1

![avif](blender5.avif)

*This whole project has been created by AiCodeGen-ng AI programming agent with less than five subsequent prompt inputs.*
