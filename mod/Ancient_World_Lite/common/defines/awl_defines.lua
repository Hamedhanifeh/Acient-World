NDefines.NGame.START_DATE = "274.4.1.12"
NDefines.NGame.END_DATE = "279.1.1.1"
NDefines.NGame.HANDS_OFF_START_TAG = "AEM"
NDefines.NGame.TENSION_TIME_SCALE_START_DATE = "274.4.1.12"

-- 274 AUC corresponds to 480 BCE.  AUC increases normally, so the campaign
-- advances through 479, 478 and 477 BCE without asking the engine to parse a
-- negative year.
NDefines.NTechnology.BASE_YEAR_AHEAD_PENALTY_FACTOR = 1.0

-- Ancient armies depend on roads, depots, animals and manpower rather than
-- petroleum.  These static overrides keep the simulation light and remove the
-- modern fuel bottleneck without adding scripted maintenance ticks.
NDefines.NCountry.STARTING_FUEL_RATIO = 0
NDefines.NCountry.BASE_FUEL_GAIN_PER_OIL = 0
NDefines.NCountry.BASE_FUEL_GAIN = 0
NDefines.NCountry.BASE_FUEL_CAPACITY = 1

-- Workshops are slower and less efficient than twentieth-century factories,
-- while dockyards can still replace inexpensive timber-built oared vessels.
NDefines.NProduction.BASE_FACTORY_SPEED = 2.0
NDefines.NProduction.BASE_FACTORY_SPEED_MIL = 2.0
NDefines.NProduction.BASE_FACTORY_SPEED_NAV = 1.5
NDefines.NProduction.BASE_FACTORY_START_EFFICIENCY_FACTOR = 25
NDefines.NProduction.BASE_FACTORY_MAX_EFFICIENCY_FACTOR = 65
NDefines.NProduction.BASE_COUNTRY_ENERGY_PRODUCTION = 1000
NDefines.NProduction.BASE_ENERGY_COST = 0.01

-- Smaller ancient formations are cheap to reorganize but take time to drill.
NDefines.NMilitary.BASE_DIVISION_BRIGADE_GROUP_COST = 10
NDefines.NMilitary.BASE_DIVISION_BRIGADE_CHANGE_COST = 3
NDefines.NMilitary.BASE_DIVISION_SUPPORT_SLOT_COST = 5
NDefines.NMilitary.LAND_COMBAT_STR_DAMAGE_MODIFIER = 0.045
NDefines.NMilitary.LAND_COMBAT_ORG_DAMAGE_MODIFIER = 0.045
NDefines.NMilitary.ATTRITION_WHILE_MOVING_FACTOR = 1.4
NDefines.NMilitary.LAND_SPEED_MODIFIER = 0.04

-- Roads and wagon depots matter more than rail capacity.  The engine names are
-- retained internally for compatibility, but the player-facing text is ancient.
NDefines.NSupply.SUPPLY_HUB_FULL_MOTORIZATION_BONUS = 1.2
NDefines.NSupply.SUPPLY_HUB_FULL_MOTORIZATION_TRUCK_COST = 35
NDefines.NSupply.RAILWAY_BASE_FLOW = 5
NDefines.NSupply.RAILWAY_FLOW_PER_LEVEL = 2
NDefines.NSupply.INFRA_TO_SUPPLY = 0.45
NDefines.NSupply.SUPPLY_BASE_MULT = 0.3
NDefines.NSupply.DEFAULT_STARTING_TRUCK_RATIO = 1.0
NDefines.NSupply.DEFAULT_STARTING_TRAIN_RATIO = 0.5
NDefines.NSupply.TRUCK_ATTRITION = 0.005
