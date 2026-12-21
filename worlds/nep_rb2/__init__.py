import logging
import json
import os
import pkgutil
import typing
import settings
from typing import Set, Dict, Any, Callable, Optional

from BaseClasses import CollectionState, Region,Item
from worlds.AutoWorld import World
from worlds.LauncherComponents import Component, Type, components, launch_subprocess
from Options import Option

from .region import *
from .items import NepRb2Item, item_table,progressiveGear
from .region import loadLocations,Nep2RegionDeft
from .options import NepRb2Options
from .names import ItemNames
from .globals import ApNamesToRule
from .logic_rules import NepRB2Logic
from .Web import Rb2Web

class NepRb2World(World):
    """Nep"""

    game="Hyperdimension Neptunia Re;Birth 2 Sisters Generation"
    ut_can_gen_without_yaml = True
    options: NepRb2Options
    options_dataclass = NepRb2Options
    location_name_to_id = {loc_data["LocationName"]: loc_data["LocationID"] for loc_data in loadLocations if loc_data["LocationID"] != 0}

    item_name_to_id = {name: data.code for name, data in item_table.items()}
    item_pool: list[NepRb2Item] = []
    disabled_locations = Set[str]

    web = Rb2Web()

    def __init__(self, multiworld, player):
        super().__init__(multiworld, player)
        self.item_quantities = {name: 0 for name, data in item_table.items()}
        self.available_items = [item for item,quantity in self.item_quantities.items() if item_table[item].max_quantity > quantity]

    def create_item(self, name:str) -> NepRb2Item:
        if name in item_table:
            return NepRb2Item(name, item_table[name].classification, item_table[name].code, self.player)
        name = ItemNames.healing_grass
        return NepRb2Item(name, item_table[name].classification, item_table[name].code, self.player)
    
    def collect(self, state: CollectionState, item: Item) -> bool:
        change = super().collect(state, item)
        if change and item.name in ApNamesToRule["Character"]:
            character_info = ApNamesToRule["Character"][item.name]
            weapon_info = RuleToApNames["ProgressiveGear"][character_info["Name"]]
            #if character_info["Name"] in state._NepRB2_Character_Power[self.player]["characterTier"]:
            #    raise ValueError("[NepRB2_State] Character entry duplicated")
            state._NepRB2_Character_Power[self.player]["characterTier"][character_info["Name"]] = state.count(weapon_info["DisplayName"],self.player)
            NepRB2Logic.calculate_power(state,self.player)
        elif change and item.name in ApNamesToRule["ProgressiveGear"]:
            weapon_info = ApNamesToRule["ProgressiveGear"][item.name]
            if weapon_info["Name"] in state._NepRB2_Character_Power[self.player]["characterTier"]:
                state._NepRB2_Character_Power[self.player]["characterTier"][weapon_info["Name"]] = state.count(weapon_info["DisplayName"],self.player)
                NepRB2Logic.calculate_power(state,self.player)
        return change

    def remove(self, state: CollectionState, item: Item) -> bool:
        change = super().remove(state, item)
        if change and item.name in ApNamesToRule["Character"]:
            info = ApNamesToRule["Character"][item.name]
            weapon_info = RuleToApNames["ProgressiveGear"][info["Name"]]
            if info["Name"] not in state._NepRB2_Character_Power[self.player]["characterTier"]:
                raise ValueError("[NepRB2_State] Character entry missing")
            if state.count(item.name,self.player) <= 0:
                del(state._NepRB2_Character_Power[self.player]["characterTier"][info["Name"]])
                NepRB2Logic.calculate_power(state,self.player)
        elif change and item.name in ApNamesToRule["ProgressiveGear"]:
            weapon_info = ApNamesToRule["ProgressiveGear"][item.name]
            if weapon_info["Name"] in state._NepRB2_Character_Power[self.player]["characterTier"]:
                state._NepRB2_Character_Power[self.player]["characterTier"][weapon_info["Name"]] = state.count(weapon_info["DisplayName"],self.player)
                NepRB2Logic.calculate_power(state,self.player)
        return change 

    def create_regions(self) -> None:
        self.disabled_locations = set()
        a = Nep2RegionDeft(self.multiworld,self.player,self.options)
        a.set_regions()
        a.connect_regions()
        a.set_locations()
        # Create
        #devin = Nep2RegionDef(self.multiworld,self.player,self.options)
        #devin.setup_regions()
        #devin.setup_dungeon_entrace()
        #devin.setup_locations()
        #set_win_condition(self)
        #self.createJsonFiles()

    def create_items(self) -> None:
        item_pool= []
        item_pool.append(self.create_item(ItemNames.key_old_sword))

        for name, data in item_table.items():
            self.item_quantities[name] = data.default_quantity

        if self.options.random_character.value > 0:
            self.starting_character = self.random.choice(list(ApNamesToRule["Character"].keys()))
        else:
            self.starting_character = "Character - Nepgear"
        self.multiworld.push_precollected(self.create_item(self.starting_character))
        self.multiworld.push_precollected(self.create_item("Dungeon - Virtua Forest"))
        del self.item_quantities[self.starting_character]
        del self.item_quantities["Dungeon - Virtua Forest"]

        numbersOfItemsInTheGame = len(self.multiworld.get_unfilled_locations(self.player))

        for item,quantity in self.item_quantities.items():
            item_pool += [self.create_item(item) for _ in range(0, quantity)]


        numbersOfItemsInTheGame = len(self.multiworld.get_unfilled_locations(self.player))
        self.available_items = [item for item,quantity in self.item_quantities.items() if item_table[item].max_quantity > quantity]

        while numbersOfItemsInTheGame > len(item_pool):
            item_pool.append(self.create_item(self.get_filler_item_name()))

        self.multiworld.itempool += item_pool

    def set_rules(self) -> None:
        """
        Set remaining rules (for now this is just the win condition). 
        """
        self.multiworld.completion_condition[self.player] = \
            lambda state: state.has("VICTORY",self.player)
        
    def get_filler_item_name(self) -> str:
        if len(self.available_items) == 0:
            raise RuntimeError("No items available as filler")
        chosen = self.random.choice(self.available_items)
        self.item_quantities[chosen] += 1
        if self.item_quantities[chosen] >= item_table[chosen].max_quantity:
            self.available_items.remove(chosen)
        return chosen
    
    def fill_slot_data(self) -> dict:
        return {
            "options":self.options.get_options(),
            "gear_progression":progressiveGear,
            "start_character":ApNamesToRule["Character"][self.starting_character]["ID"]
        }
    @staticmethod
    def interpret_slot_data(slot_data: dict[str, Any]) -> dict[str, Any]:
        # Trigger a regen in UT
        return slot_data
    
    def generate_early(self) -> None:
        re_gen_passthrough = getattr(self.multiworld, "re_gen_passthrough", {})
        if re_gen_passthrough and self.game in re_gen_passthrough:
            # Get the passed through slot data from the real generation
            slot_data: dict[str, Any] = re_gen_passthrough[self.game]

            slot_options: dict[str, Any] = slot_data.get("options", {})
            # Set all your options here instead of getting them from the yaml
            for key, value in slot_options.items():
                opt: Optional[Option] = getattr(self.options, key, None)
                if opt is not None:
                    # You can also set .value directly but that won't work if you have OptionSets
                    setattr(self.options, key, opt.from_any(value))


