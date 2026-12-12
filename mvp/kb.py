"""Job knowledge: what a job usually involves, what commonly costs extra, what to ask, and upkeep intervals.

Written by hand from general, public guidance. No prices: the app never invents a price; it only uses the
amounts the customer types. Intervals are typical ranges; the customer is told to check their manual.
"""

JOBS = {
    "ac_service": {
        "name": "AC service or repair",
        "scope": ["Cleaning filters, cooling coil and drain tray of the indoor unit",
                  "Checking the outdoor unit and cooling performance",
                  "Checking for water leakage from the indoor unit"],
        "extras": ["Gas top-up or refill", "Spare parts (capacitor, PCB, fan motor)",
                   "Outdoor unit deep cleaning", "A ladder or stand if the unit is high up",
                   "Installation or uninstallation if you are moving"],
        "ask": ["Is the outdoor unit included, or only the indoor unit?",
                "If gas is needed, how is it charged: a fixed price, or by weight or pressure?",
                "Are spare parts extra, and will you show me the old part?",
                "If the problem comes back, do you come again for free? For how many days?",
                "Is there a visit or inspection fee if I don't go ahead?"],
        "upkeep": {"label": "AC service", "months": 6,
                   "note": "Most households service split ACs before summer, and again after heavy use. Check your AC's manual."},
    },
    "deep_cleaning": {
        "name": "Home or bathroom deep cleaning",
        "scope": ["Scrubbing floors, tiles and fittings in the rooms you choose",
                  "Removing hard-water stains and grime", "Dusting reachable surfaces"],
        "extras": ["Sofa, carpet or mattress shampooing", "Inside cabinets, fridge or oven",
                   "Walls, ceilings and windows from outside", "Extra rooms or balconies"],
        "ask": ["Which rooms and surfaces are included, exactly?",
                "Do you bring the chemicals and machines, or do I provide them?",
                "How many people will come, and for how many hours?",
                "If I'm not happy with an area, will you redo it? Until when?"],
        "upkeep": {"label": "Bathroom deep clean", "months": 3,
                   "note": "Many households deep clean bathrooms every few months and the full home before festivals or moving."},
    },
    "plumbing": {
        "name": "Plumbing (tap, leak, blockage, fitting)",
        "scope": ["Diagnosing the leak or blockage", "Fixing or replacing the fitting you asked about"],
        "extras": ["Parts (tap, valve, pipe, washer)", "Wall or tile work if the pipe is concealed",
                   "A second visit to bring parts", "Visit or inspection charge"],
        "ask": ["Is the price per job or per hour? What if it takes longer?",
                "Are parts extra? Can I buy them myself?",
                "If the leak comes back, will you fix it free? For how many days?",
                "Is there a charge just to come and look?"],
        "upkeep": {"label": "Geyser descaling / plumbing check", "months": 12,
                   "note": "Geysers in hard-water areas are often descaled once a year. Check your geyser's manual."},
    },
    "electrical": {
        "name": "Electrical (fan, light, switch, wiring)",
        "scope": ["Diagnosing the fault", "Installing or repairing the item you asked about"],
        "extras": ["Material (wire, switch, MCB, fan parts)", "Time spent buying material",
                   "Wiring work inside walls", "Visit or inspection charge"],
        "ask": ["Is it charged per item, per visit or per hour?",
                "Is time spent buying material charged?",
                "If it stops working again, do you come back free? For how many days?",
                "Will you check the earthing and the MCB while you are here?"],
        "upkeep": None,
    },
    "appliance_repair": {
        "name": "Appliance repair (washing machine, fridge, RO, TV)",
        "scope": ["Inspecting the appliance and diagnosing the fault", "Repair if parts are available"],
        "extras": ["Spare parts", "Taking the appliance to a workshop", "Gas charging (fridge)",
                   "Filters and membranes (RO)"],
        "ask": ["What is the inspection charge, and is it adjusted in the repair?",
                "Are the parts original or compatible? What warranty do the parts have?",
                "If the same fault comes back, is the repair redone free? For how many days?"],
        "upkeep": {"label": "RO purifier filter check", "months": 6,
                   "note": "RO filters are usually checked every few months, depending on water quality. Check your purifier's manual."},
    },
    "pest_control": {
        "name": "Pest control",
        "scope": ["Treating the pests you name (cockroaches, ants, termites, bed bugs)"],
        "extras": ["A second or follow-up treatment", "Termite drilling", "Larger home size"],
        "ask": ["Which pests are covered, and which chemicals are used? Is it safe with kids and pets?",
                "How long must we stay out?", "If the pests come back, is a re-treatment free? Until when?"],
        "upkeep": {"label": "Pest control", "months": 4,
                   "note": "General cockroach and ant treatments are often repeated every few months. Ask your provider."},
    },
    "carpentry": {
        "name": "Carpentry (door, cupboard, furniture)",
        "scope": ["Repairing or adjusting the item you asked about"],
        "extras": ["Hardware (hinges, channels, locks)", "New wood or laminate", "Polish or paint"],
        "ask": ["Is hardware extra? Which brand?", "Is it per item or per hour?",
                "If it loosens again, do you come back free? For how many days?"],
        "upkeep": None,
    },
    "salon_at_home": {
        "name": "Salon or grooming at home",
        "scope": ["The services you choose, with the products named in the package"],
        "extras": ["Add-on services", "Premium products", "Travel or convenience charge"],
        "ask": ["Which brand of products will be used, and are they single-use or sealed?",
                "How long will it take?", "If I'm unhappy, what happens?"],
        "upkeep": {"label": "Salon appointment", "months": 1, "note": "Set this to whatever rhythm you like."},
    },
}

# Plain words people type -> job key (used by the router and the scenario picker)
JOB_WORDS = {
    "ac_service": ["ac", "air condition", "aircon", "split", "cooling", "gas refill"],
    "deep_cleaning": ["clean", "bathroom", "kitchen", "deep", "sofa", "maid"],
    "plumbing": ["tap", "leak", "plumb", "pipe", "drain", "flush", "geyser", "blockage", "clog"],
    "electrical": ["fan", "light", "switch", "wiring", "electric", "socket", "mcb", "inverter"],
    "appliance_repair": ["washing machine", "fridge", "refrigerator", "ro ", "purifier", "tv", "microwave", "chimney"],
    "pest_control": ["pest", "cockroach", "termite", "ant", "bed bug", "rat"],
    "carpentry": ["door", "cupboard", "hinge", "furniture", "wardrobe", "carpent", "drawer"],
    "salon_at_home": ["salon", "facial", "wax", "haircut", "massage", "manicure", "pedicure"],
}

SAFETY = {
    "gas": "If you smell gas: don't switch any light or appliance on or off, open doors and windows, turn off the "
           "cylinder regulator or main valve, leave the area and call your gas provider's emergency number or 112.",
    "electric": "If there are sparks, burning smell or smoke: switch off the main switch (MCB) if it is safe to reach, "
                "don't touch wet switches, keep people away, and call an electrician. If there is fire, call 101 or 112.",
    "water": "For a burst pipe or flooding: close the main water valve, switch off power to wet areas, and move "
             "electrical items off the floor before calling a plumber.",
}
