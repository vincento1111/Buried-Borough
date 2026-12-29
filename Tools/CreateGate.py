"""Rebuild the two-sided animated surface inside the Bell Market gate."""
from pathlib import Path
import unreal as u

assets = u.EditorAssetLibrary
graph = u.MaterialEditingLibrary
path = '/Game/Art/M_BellGate'
if assets.does_asset_exist(path):
    material = assets.load_asset(path)
    graph.delete_all_material_expressions(material)
else:
    material = u.AssetToolsHelpers.get_asset_tools().create_asset(
        'M_BellGate', '/Game/Art', u.Material, u.MaterialFactoryNew())
material.set_editor_property('two_sided', True)
material.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT)
material.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED)

def custom(code, inputs, kind, height):
    node = graph.create_material_expression(material, u.MaterialExpressionCustom, -400, height)
    node.set_editor_property('code', code)
    node.set_editor_property('output_type', kind)
    pins = []
    for name in inputs:
        pin = u.CustomInput()
        pin.set_editor_property('input_name', name)
        pins.append(pin)
    node.set_editor_property('inputs', pins)
    for name, expr in inputs.items():
        assert graph.connect_material_expressions(expr, '', node, name)
    return node

uv = graph.create_material_expression(material, u.MaterialExpressionTextureCoordinate, -750, -80)
clock = graph.create_material_expression(material, u.MaterialExpressionTime, -740, 100)
mask = custom('return 1.0-step(0.5,length(Coord-0.5));', dict(Coord=uv),
              u.CustomMaterialOutputType.CMOT_FLOAT1, -220)
vortex = custom(Path(__file__).with_name('BellGate.ush').read_text(), dict(Coord=uv, Seconds=clock),
                u.CustomMaterialOutputType.CMOT_FLOAT3, 80)
assert graph.connect_material_property(mask, '', u.MaterialProperty.MP_OPACITY_MASK)
assert graph.connect_material_property(vortex, '', u.MaterialProperty.MP_EMISSIVE_COLOR)
graph.recompile_material(material)
assert assets.save_loaded_asset(material, only_if_is_dirty=False)
u.log('Bell gate material ready')
