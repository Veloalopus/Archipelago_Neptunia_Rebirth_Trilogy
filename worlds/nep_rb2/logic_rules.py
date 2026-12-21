"""
This module defines helper methods used for evaluating rule lambdas.
Its probably a little haphazardly sorted.. but the method names are descriptive
enough for it not to be confusing.
"""
from BaseClasses import CollectionState, MultiWorld,Region,Entrance
from .globals import RuleToApNames
from .options import NepRb2Options
from worlds.AutoWorld import LogicMixin
from typing import Dict,Set
from .globals import RuleToApNames,ApNamesToRule,DungeonIdDict,EnemyDict


class NepRB2LogicMixing(LogicMixin):
    def init_mixin(self,multiworld: MultiWorld):
        self._NepRB2_Character_Power = {
            player:{ 
                "characterTier":
                    {},
                "currentPower":0
                } for player in multiworld.get_game_players("Hyperdimension Neptunia Re;Birth 2 Sisters Generation")
        }

    def copy_mixin(self, new_state: CollectionState) -> CollectionState:
        new_state._NepRB2_Character_Power = {
            player: {
                "characterTier":dict(powerDict["characterTier"]),
                "currentPower":powerDict["currentPower"]
            }for player, powerDict in self._NepRB2_Character_Power.items()
        }
        return new_state

    

class NepRB2Logic():
    def can_reach_enemy(enemy:int,state:CollectionState,player:int):
        if enemy in EnemyDict:
            return state.can_reach_location(EnemyDict[enemy]["LocationName"],player)
        raise ValueError(f"Enemy {enemy} not known.")            


    def can_reach_dungeon(dungeon:str,changeFlag:int,state:CollectionState,player:int):
        return state.can_reach_region(dungeon,player)

    def has_item(group:str,item:str,state:CollectionState,player:int,count:int = 1):
        #change item to itemdisplay name
        if group not in RuleToApNames:
            raise ValueError(f"Item group does not exist.[{group}]")
        if  item not in RuleToApNames[group]:
            raise ValueError(f"Item does not exist.[{item}]")
        return state.has(RuleToApNames[group][item]["DisplayName"],player,count)

    def dungeon_unlocked(dungeon:str,state:CollectionState,player:int):
        if dungeon not in RuleToApNames["Dungeon"]:
            raise ValueError(f"Dungeon does not exist.[{dungeon}]")
        return state.has(RuleToApNames["Dungeon"][dungeon]["DisplayName"],player)

    def has_level(level:int,state:CollectionState,player:int):
        return state.has(f"LEVEL_{level}",player)

    def calculate_power(state:CollectionState,player:int):
        characterPower = []
        for ruleChar,count in state._NepRB2_Character_Power[player]["characterTier"].items():
                power_list = RuleToApNames["ProgressiveGear"][ruleChar]["Power"]
                tier = min(count,len(power_list)-1)
                characterPower.append(power_list[tier])

        characterPower.sort(reverse=True)
        playerStrength = 0
        for i in range(0,4):
            if i >= len(characterPower): break
            playerStrength += characterPower[i]
        state._NepRB2_Character_Power[player]["currentPower"] = playerStrength

    def has_power(power:int,state:CollectionState,player:int):
        return state._NepRB2_Character_Power[player]["currentPower"] >= power

    def has_defense(armor:int,state:CollectionState,player:int):
        return state.has(RuleToApNames["ProgressiveGear"]["ARMOR"]["DisplayName"],player,armor)
    
    def has_material(item:str,state:CollectionState,player:int):
        return state.has(f"FARM_{item}",player)
        
    def can_craft(item:str,state:CollectionState,player:int):
        return state.has(f"CRAFT_{item}",player)
    
    def has_dungeon_state(dungeonId:int,change:int,state:CollectionState,player:int):
        replace = {9:8,
                   11:10,
                   14:13,
                   16:15,
                   19:18,
                   24:20,
                   23:22
                   }
        if dungeonId in replace:
            dungeonId = replace[dungeonId]

        match change:
            case 1:
                return state.has(f"CHANGE_ENEMIES_DUNGEON{dungeonId}",player)
            case 2:
                return state.has(f"CHANGE_DUNGEON_DUNGEON{dungeonId}",player)
            case 3:
                return state.has(f"CHANGE_LOOT_DUNGEON{dungeonId}",player)
            
        raise ValueError("Dungeon change value error")            

    def has_ApEvent(event:str,state:CollectionState,player:int):
        return state.has(event,player)