import json,pkgutil
from importlib.resources import files

from . import Nep2RBTestBase

class TestApWorld(Nep2RBTestBase):
    resources = files(__name__) / '..' / 'resources' / 'items' 
    def test_Region(self) -> None:
        region = "Darkness 60"
        items = [self.get_item_by_name("Dungeon - Darkness 60")]
        self.assertFalse(self.can_reach_region(region))
        #is already precollected
        #self.collect([self.get_item_by_name("Character - Nepgear")])
        self.assertFalse(self.can_reach_region(region))
        self.collect(items)
        self.assertTrue(self.can_reach_region(region))

    def test_Progressive_Gear(self) -> None:
        file = self.resources / 'ProgressiveGear.json'
        file = file.open()
        progessiveGear = json.load(file)
        file.close
        failedChar = []
        for character in progessiveGear:
            if len(character["Power"]) != len(character["Gear"]):
                failedChar.append(character["Name"])
        self.assertTrue(len(failedChar) == 0,"Not every Weapon tier has a power value!"+",".join(failedChar))
        for character in progessiveGear:
            # Quantity - 1 because Tier 0 is always available
            if character["Maximum_Quantity"] < len(character["Gear"])-1:
                failedChar.append(character["Name"])
        self.assertTrue(len(failedChar) == 0,"Not enough Weapons in pool!  "+",".join(failedChar))
        
    def test_Goal(self) -> None:
        self.collect_all_but([])
        self.assertTrue(self.can_reach_location("Gamindustri Graveyard - Deity Of Sin Arfoire"))

    def test_Farm_Material(self) -> None:
        items = ["Progressive Armor","Noire - Progressive Weapons","Character - Histoire","LEVEL_20","Dungeon - Midcompany","ADD_ENEMIES_MIDCOMPANY","CHANGE_ITEMS_MIDCOMPANY","CHANGE_DUNGEON_MIDCOMPANY"]
        self.collect_by_name(items)
        self.assertTrue(self.can_reach_region("Midcompany"))
        self.assertFalse(self.can_reach_region("Midcompany - Add Enemies - Killmochine"))
        self.assertFalse(self.can_reach_location("Farm PACHIMON_CIRCUIT"))