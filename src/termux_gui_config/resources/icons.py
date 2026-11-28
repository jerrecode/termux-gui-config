"""Public icon resolution API; bytes are returned without implicit installation."""
from ..icons import IconRegistry, IconRenderer
from ..resolution import resolve as resolve_settings

def resolve(role, *, app_id=None, home=None, pack=None):
    snapshot=resolve_settings(app_id,home=home)
    return IconRenderer(IconRegistry(home),pack=pack or snapshot.icon_pack,palette=snapshot.colors).get(role)
__all__=["resolve","IconRegistry","IconRenderer"]
