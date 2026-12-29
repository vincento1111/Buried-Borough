"""Run via the Unreal Python commandlet with Interchange.FeatureFlags.Import.FBX=False."""
from pathlib import Path
import unreal as ue

dest = "/Game/Knight"
tools = ue.AssetToolsHelpers.get_asset_tools()
def import_file(name, options=None):
    task = ue.AssetImportTask()
    task.filename = str(Path(__file__).with_name(name))
    task.destination_path = dest
    task.automated = True
    task.replace_existing = True
    task.save = True
    if options:
        task.options = options
    tools.import_asset_tasks([task])
    ue.log(str(task.imported_object_paths))

options = ue.FbxImportUI()
options.automated_import_should_detect_type = False
options.mesh_type_to_import = ue.FBXImportType.FBXIT_SKELETAL_MESH
options.import_as_skeletal = True
options.import_mesh = True
options.import_materials = False
options.import_textures = False
options.create_physics_asset = False
options.import_animations = True
options.anim_sequence_import_data.set_editor_property('use_default_sample_rate',True)
options.skeletal_mesh_import_data.set_editor_property('normal_import_method',ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
assets = ue.EditorAssetLibrary
if not assets.does_asset_exist(dest + "/KnightKit"):
    import_file('KnightKit.fbx', options)
assets.save_directory(dest)
if not assets.does_asset_exist(dest + "/knight_texture"):
    import_file('knight_texture.png')
mesh = assets.load_asset(dest + "/KnightKit")
ue.log(str(mesh.get_bounds()))
mat = assets.load_asset(dest + "/M_Knight") if assets.does_asset_exist(dest + "/M_Knight") else None
if not mat:
    mat = tools.create_asset("M_Knight", dest, ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("used_with_skeletal_mesh", True)
    mat.set_editor_property("two_sided", True)
    graph = ue.MaterialEditingLibrary
    sample = graph.create_material_expression(mat, ue.MaterialExpressionTextureSample, -480, -220)
    sample.set_editor_property("texture",assets.load_asset(dest + "/knight_texture"))
    assert graph.connect_material_property(sample, "RGB", ue.MaterialProperty.MP_BASE_COLOR)
    glow = graph.create_material_expression(mat, ue.MaterialExpressionMultiply, -240, 120)
    glow.set_editor_property("const_b", .1)
    assert graph.connect_material_expressions(sample, "RGB", glow, "A")
    assert graph.connect_material_property(glow, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    graph.recompile_material(mat)
    assert assets.save_loaded_asset(mat)
mesh.modify()
slots = list(mesh.get_editor_property("materials"))
for slot in slots:
    slot.set_editor_property("material_interface", mat)
mesh.set_editor_property("materials",slots)
assert mesh.get_editor_property("materials")[0].get_editor_property("material_interface") == mat
assert assets.save_loaded_asset(mesh, only_if_is_dirty=False)
ue.log("Knight imported")
