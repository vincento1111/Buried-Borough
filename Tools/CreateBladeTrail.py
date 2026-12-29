"""Rebuild the vertex-colour material on the short-lived blade ribbons."""
import unreal as u

assets=u.EditorAssetLibrary
graph=u.MaterialEditingLibrary
path='/Game/Art/M_SteelTrail'
if assets.does_asset_exist(path):
    material=assets.load_asset(path)
    graph.delete_all_material_expressions(material)
else:
    material=u.AssetToolsHelpers.get_asset_tools().create_asset(
        'M_SteelTrail','/Game/Art',u.Material,u.MaterialFactoryNew())
material.set_editor_property('two_sided',True)
material.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
material.set_editor_property('blend_mode',u.BlendMode.BLEND_ADDITIVE)
color=graph.create_material_expression(material,u.MaterialExpressionVertexColor,-390,40)
assert graph.connect_material_property(color,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
assert graph.connect_material_property(color,'A',u.MaterialProperty.MP_OPACITY)
graph.recompile_material(material)
assert assets.save_loaded_asset(material,only_if_is_dirty=False)
u.log("Steel trail material ready")
