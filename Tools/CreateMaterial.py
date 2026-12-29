"""Build the parameterized material used for all blockout geometry."""
import unreal as ue

asset_path = "/Game/Art/M_Borough"
assets = ue.EditorAssetLibrary
graph = ue.MaterialEditingLibrary
if not assets.does_asset_exist(asset_path):
    material = ue.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_Borough", "/Game/Art", ue.Material, ue.MaterialFactoryNew())
    material.set_editor_property("used_with_instanced_static_meshes", True)

    def node(kind, x, y, **values):
        expr = graph.create_material_expression(material, kind, x, y)
        for key, value in values.items():
            expr.set_editor_property(key, value)
        return expr

    color = node(ue.MaterialExpressionVectorParameter, -690, -220,
                 parameter_name="Color", default_value=ue.LinearColor(.4, .45, .5, 1))
    glow = node(ue.MaterialExpressionScalarParameter, -690, 130,
                parameter_name="Glow", default_value=.12)
    rough = node(ue.MaterialExpressionScalarParameter, -310, 50,
                 parameter_name="Roughness", default_value=.68)
    product = node(ue.MaterialExpressionMultiply, -330, 260)
    assert graph.connect_material_expressions(color, "", product, "A")
    assert graph.connect_material_expressions(glow, "", product, "B")
    assert graph.connect_material_property(color, "", ue.MaterialProperty.MP_BASE_COLOR)
    assert graph.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS)
    assert graph.connect_material_property(product, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    graph.recompile_material(material)
    assert assets.save_loaded_asset(material)
    ue.log("Borough material saved")
