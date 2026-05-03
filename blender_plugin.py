import bpy
from bpy_extras.io_utils import ImportHelper
import mathutils

import os
import tempfile
import json

try:
    # works in blender 5.0+
    from . import bm3_to_gltf
except ImportError:
    # needed for blender 4.0
    import sys
    sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
    import bm3_to_gltf

# For blender 4.0.0 (not needed for 5.0+)
bl_info = {
    "name": "BM3 Importer (.BM3)",
    "author": "AICodeGen-ng",
    "version": (1, 0, 0, 0),
    "blender": (4, 0, 0)
}

class ImportBM3(bpy.types.Operator, ImportHelper):
    "Load a BM3 file"
    bl_idname = "import_scene.bm3"
    bl_label = "Import BM3"
    bl_options = {'PRESET', 'UNDO'}

    filter_glob: bpy.props.StringProperty(default="*.BM3;*.bm3", options={'HIDDEN'})
    # filepath defined in ImportHelper
    directory: bpy.props.StringProperty(subtype='DIR_PATH', options={'HIDDEN'})
    dirpath: bpy.props.StringProperty(subtype='DIR_PATH', options={'HIDDEN'})
    files: bpy.props.CollectionProperty(type=bpy.types.OperatorFileListElement)

    at_cursor: bpy.props.BoolProperty(
        default=False,
        name="Place at cursor",
        description="Place imported objects at the cursor position instead of World Origin"
    )
    space_along: bpy.props.EnumProperty(
        default='NONE',
        name="",                                        
        description='When importing multiple files, space them out along which axes?',
        items=[
            ('NONE', 'Do not', 'NONE', 1),
            ('X', 'X', 'X', 'AXIS_FRONT', 2),
            ('Y', 'Y', 'Y', 'AXIS_SIDE', 3),
            ('Z', 'Z', 'Z', 'AXIS_TOP', 4),
        ])

    def execute(self, context):
        if len(self.files) > 1:
            directory = None
            if os.path.isdir(self.directory):
                directory = self.directory
            elif os.path.isdir(self.dirpath):
                directory = self.dirpath
            if directory is None:
                raise OSError("Can't import multiple files. Can't determine directory. Try importing files one by one")
                return {'CANCELLED'}
            files = [os.path.join(directory, f.name) for f in self.files]
        else:
            files = [self.filepath]

        original_cursor_location = context.scene.cursor.location.copy()

        try:
            if not self.at_cursor and self.space_along:
                # because we use the cursor to position the items
                context.scene.cursor.location = [0,0,0]

            first_item = True
            for file in files:
                bm3_manifest, bm3_binary = bm3_to_gltf.retrieve_bm3(file)

                bm3_manifest = bm3_manifest.decode('utf-8')
                bm3_manifest = json.loads(bm3_manifest)

                result = bm3_to_gltf.bm3_to_gtlf_ai(bm3_manifest, bm3_binary, bundle_images=True, image_basename=None, info=True)

                before = set(bpy.data.objects)
                # we can't use context manager here because NamedTemporaryFile supports delete_on_close only since py3.12
                # and we need to close the file before openining it again because windoze (on POSIX we would just flush before
                # opening and didnt give a damn about delete or delete_on_close and let NamedTemporaryFile do its' work)
                tmp_file = tempfile.NamedTemporaryFile(mode="w", prefix="bm3_converter_", suffix=".gltf", delete=False)
                try:
                    json.dump(result, tmp_file, indent=4)
                    tmp_file.close()
                    bpy.ops.import_scene.gltf(filepath=tmp_file.name)
                finally:
                    try:
                        tmp_file.close()
                    except OSError:
                        # closed already perhaps
                        pass
                    os.unlink(tmp_file.name)

                after = set(bpy.data.objects)

                try:
                    self.position_items(context, [obj for obj in after-before if obj.parent is None], first_item=first_item)
                except:
                    self.report({'WARNING'}, "Failed to position items properly")

                first_item = False
        finally:
            context.scene.cursor.location = original_cursor_location

        return {'FINISHED'}

    def position_items(self, context, objects, first_item):
        if self.at_cursor and self.space_along == 'NONE':
            for obj in objects:
                if obj.parent is None:
                    obj.location = context.scene.cursor.location
        elif self.at_cursor or self.space_along != 'NONE':
            for obj in objects:
                if obj.parent is not None: continue
                # NOTE: we need to get the coordinates when the item is placed at 0,0,0 (after import)
                # because bpy.context.view_layer.update() (and other refresh functions)
                # in blender seem to be unreliable (.matrix_world sometimes does not get updated)
                # by doing this calculation when the item is at 0,0,0 we don't rely on
                # matrix_world being updated correctly
                # => call get_obj_dimension BEFORE moving the object using obj.location = ....
                bpy.context.view_layer.update()  # still good practice to call the update now
                # in the GLTF created from the BM3 the origin is usually in the middle of X and Y coord
                # and at the 0 Z coord, so we add the half_size for X and Y, but not for Z
                if self.space_along == 'X':
                    imported_obj_depth = get_obj_dimension(obj, 'X')
                    # a half depth of the current object
                    if not first_item:
                        context.scene.cursor.location.x += imported_obj_depth/2
                    obj.location = context.scene.cursor.location
                    # from the next iteration's point fo view: a half depth of the last object
                    context.scene.cursor.location.x += imported_obj_depth/2
                elif self.space_along == 'Y':
                    imported_obj_width = get_obj_dimension(obj, 'Y')
                    # a half width of the current object
                    if not first_item:
                        context.scene.cursor.location.y += imported_obj_width/2
                    obj.location = context.scene.cursor.location
                    # from the next iteration's point fo view: a half depth of the last object
                    context.scene.cursor.location.y += imported_obj_width/2
                elif self.space_along == 'Z':
                    imported_obj_height = get_obj_dimension(obj, 'Z')
                    obj.location = context.scene.cursor.location
                    context.scene.cursor.location.z += imported_obj_height

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = False
        layout.use_property_decorate = False

        if bpy.app.version[0] <= 4 and bpy.app.version[1] <= 1:
            # bit less eye kennedy but make it work with older blender 4.0 
            column = layout.column()
            row = column.row()
            row.prop(self, "at_cursor")
            row.label(text="", icon='CURSOR' if self.at_cursor else 'OBJECT_ORIGIN')
            row2 = column.row()
            row2.label(text="Space out imports along axis:")
            row3 = column.row()
            row3.prop(self, "space_along")
        else:
            column = layout.column(align=True)
            column.separator(factor=2, type="SPACE")

            row = column.row(align=True)
            row.prop(self, "at_cursor")
            row.label(text="", icon='CURSOR' if self.at_cursor else 'OBJECT_ORIGIN')

            column.separator(factor=1.2, type="SPACE")

            row2 = column.row(align=True)
            row2.label(text="Space out imports along axis:")

            column.separator(factor=0.6, type="SPACE")

            row3 = column.row(align=True)
            row3.prop(self, "space_along")


def get_obj_dimension(obj, dimension):
    min_v, max_v = get_extremes_recursive(obj, dimension)
    if min_v < 0 and max_v > 0:
        size = -1*min_v + max_v
    else:
        size = abs(max_v) - abs(min_v)
    return size

def get_extremes_recursive(obj, axis):
    min_v, max_v = get_extremes(obj, axis)
    for o in obj.children_recursive:
        min_o, max_o = get_extremes(o, axis)
        if min_v is None or min_o < min_v:
            min_v = min_o
        if max_v is None or max_o > max_v:
            max_v = max_o
    return min_v,max_v
    

def get_extremes(obj, axis):
    min_v = max_v = None
    for v in obj.bound_box:
        val = obj.matrix_world @ mathutils.Vector((v[0],v[1],v[2]))
        if axis.lower() == "x":
            val = val[0]
        elif axis.lower() == "y":
            val = val[1]
        elif axis.lower() == "z":
            val = val[2]
        else:
            raise ValueError(f"invalid axis: {axis}")
        if min_v is None or val < min_v:
            min_v = val
        if max_v is None or val > max_v:
            max_v = val
    return min_v,max_v


def menu_func_import(self, context):
    self.layout.operator(ImportBM3.bl_idname, text="BM3 files (.BM3)")

def register():
    bpy.utils.register_class(ImportBM3)
    bpy.types.TOPBAR_MT_file_import.append(menu_func_import)

def unregister():
    bpy.types.TOPBAR_MT_file_import.remove(menu_func_import)
    bpy.utils.unregister_class(ImportBM3)

if __name__ == "__main__":
    register()

# vi: ft=python syntax=python
# Created with three subsequent prompt queries using AICodeGen-ng
# LICENSE: ANTI-SOURCE

# Copyright (c) 2026 AICodeGen-ng

# Permission is hereby granted to any person obtaining a copy of this software
# and associated documentation files (the "Software"), to use and distribute
# the Software free of charge. However, the Software MUST NOT BE MODIFIED
# in any way with the SOLE EXCEPTION of modifications being done through
# the AICodeGen-ng AI programming agent.
# It is explicitly forbidden to use the Software and its' source code for
# any Artificial Intelligence, Machine Learning, or Large Language Model
# training and processing in any form, with the SOLE EXCEPTION of
# the AICodeGen-ng AI programming agent.

# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
