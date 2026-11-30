"""Grade 7 (Curiosity). Written by hand from each chapter's sections and 'In a Nutshell' summary."""

CHAPTERS = [
    (1, "The Ever-Evolving World of Science", [
        ("Science keeps changing", [
            ("Science as an evolving process", "Scientific ideas change as new observations are made, and each answer opens new questions.", ["Science as a way of thinking"]),
        ]),
    ]),
    (2, "Exploring Substances: Acidic, Basic, and Neutral", [
        ("Indicators", [
            ("Acidic, basic and neutral substances", "Substances can be grouped as acidic (like lemon juice), basic (like baking soda) or neutral (like sugar water).", []),
            ("Acid-base indicator", "A substance that shows a different colour in acidic and basic solutions.", ["Acidic, basic and neutral substances"]),
            ("Litmus", "An indicator from lichens: acids turn blue litmus red and bases turn red litmus blue.", ["Acid-base indicator"]),
            ("Natural indicators", "Extracts of red rose, hibiscus, purple cabbage and turmeric change colour with acids or bases; turmeric turns red only in bases.", ["Acid-base indicator"]),
        ]),
        ("Neutralisation", [
            ("Neutralisation", "An acid and a base react to form salt and water, and heat is given out.", ["Acidic, basic and neutral substances"]),
            ("Neutralisation in daily life", "Treating ant bites with baking soda, adding lime to acidic soil and treating factory waste all use neutralisation.", ["Neutralisation"]),
        ]),
    ]),
    (3, "Electricity: Circuits and their Components", [
        ("Parts of a circuit", [
            ("Electric cell and battery", "An electric cell is a portable source of electrical energy with a positive and a negative terminal; a battery is cells joined together.", []),
            ("Electric lamp and LED", "A lamp's thin filament glows when current flows; an LED lights only when its longer wire joins the positive terminal.", ["Electric cell and battery"]),
            ("Electric switch", "A device that completes or breaks a circuit.", ["Electric circuit"]),
        ]),
        ("Circuits", [
            ("Electric circuit", "A closed path from one terminal of a cell back to the other through which current flows.", ["Electric cell and battery"]),
            ("Circuit diagram", "A drawing of a circuit using standard symbols for its parts.", ["Electric circuit"]),
            ("Conductors and insulators of electricity", "Materials that let current flow easily (conductors, like metals) and those that do not (insulators, like rubber).", ["Electric circuit"]),
        ]),
    ]),
    (4, "The World of Metals and Non-metals", [
        ("Properties of metals and non-metals", [
            ("Metals and non-metals", "Two groups of materials with different properties; metals are usually lustrous, non-metals usually dull.", ["Lustrous and non-lustrous materials"]),
            ("Malleability and ductility", "Metals can be beaten into sheets (malleable) and drawn into wires (ductile); non-metals cannot.", ["Metals and non-metals"]),
            ("Sonority", "Metals make a ringing sound when struck.", ["Metals and non-metals"]),
            ("Conduction of heat and electricity in metals", "Metals are good conductors of heat and electricity; non-metals are generally poor conductors.", ["Metals and non-metals", "Conductors and insulators of electricity"]),
        ]),
        ("Reactions of metals and non-metals", [
            ("Rusting and corrosion", "Metals get damaged in moist air; for iron this is called rusting.", ["Metals and non-metals"]),
            ("Metal and non-metal oxides", "Metals react with oxygen to give basic oxides; non-metals give acidic oxides.", ["Metals and non-metals", "Litmus"]),
            ("Uses of metals and non-metals", "Metals are used for utensils, wires and jewellery; non-metals such as oxygen are needed for life.", ["Metals and non-metals"]),
        ]),
    ]),
    (5, "Changes Around Us: Physical and Chemical", [
        ("Kinds of changes", [
            ("Physical change", "A change in shape, size or state where no new substance is formed.", []),
            ("Chemical change", "A change in which one or more new substances are formed; it is a chemical reaction.", ["Physical change"]),
            ("Rusting", "Iron reacts with oxygen and water to form rust, a chemical change.", ["Chemical change"]),
            ("Combustion", "Burning of a substance in air with heat and light given out; a chemical change.", ["Chemical change"]),
            ("Ignition temperature", "The lowest temperature at which a substance catches fire.", ["Combustion"]),
        ]),
        ("Nature of changes", [
            ("Reversible and irreversible changes", "Some changes can be undone, like melting ice; others cannot, like cooking.", ["Physical change", "Chemical change"]),
            ("Desirable and undesirable changes", "Some changes are useful, like ripening of fruit; others are not, like rusting.", ["Physical change", "Chemical change"]),
        ]),
        ("Slow changes in nature", [
            ("Weathering of rocks", "Rocks slowly break down into soil by physical and chemical changes.", ["Physical change", "Chemical change"]),
            ("Erosion", "Removal of soil and rock by flowing water and wind; a physical change.", ["Weathering of rocks"]),
        ]),
    ]),
    (6, "Adolescence: A Stage of Growth and Change", [
        ("Changes in adolescence", [
            ("Adolescence", "The period from childhood to adulthood, usually from about 10 to 19 years.", []),
            ("Puberty", "The stage when a child's body changes to become an adult capable of reproduction.", ["Adolescence"]),
            ("Secondary sexual characteristics", "Features that distinguish males and females but are not directly involved in reproduction, such as a deeper voice.", ["Puberty"]),
            ("Menstruation", "In girls, a discharge of blood about every 28 to 30 days, from puberty to about 45 to 55 years.", ["Puberty"]),
            ("Hormones", "Chemicals produced in the body that control the changes of adolescence.", ["Puberty"]),
            ("Emotional and behavioural changes", "Adolescents may have mood changes, new feelings and a wish for independence.", ["Adolescence"]),
        ]),
        ("Staying healthy", [
            ("Health during adolescence", "A balanced diet, personal hygiene, physical activity and a balanced social life keep adolescents healthy.", ["Adolescence", "Balanced diet"]),
            ("Saying no to addictive substances", "Tobacco, alcohol and drugs harm the body and mind, so it is wise to stay away from them.", ["Adolescence"]),
        ]),
    ]),
    (7, "Heat Transfer in Nature", [
        ("Ways heat moves", [
            ("Conduction", "Heat moving from the hotter part of an object to a colder part without the particles moving from their places; the main way in solids.", ["Temperature"]),
            ("Good and poor conductors of heat", "Materials that let heat pass easily (metals) and those that do not (insulators like wood).", ["Conduction"]),
            ("Convection", "Heat transfer by the actual movement of particles; the main way in liquids and gases.", ["Conduction"]),
            ("Land and sea breeze", "Winds caused by convection because land heats and cools faster than the sea.", ["Convection"]),
            ("Radiation", "Heat transfer that needs no medium, as from the Sun to the Earth.", ["Conduction", "Convection"]),
        ]),
        ("Water moving through nature", [
            ("Water cycle and precipitation", "Water moves up as vapour and comes down as rain, snow or hail, then flows back to water bodies.", ["Water cycle"]),
            ("Infiltration and groundwater", "Surface water seeps through soil and rocks (infiltration) and is stored underground as groundwater.", ["Water cycle and precipitation"]),
            ("Aquifers", "Underground layers of rock and sediment that store groundwater in their pores.", ["Infiltration and groundwater"]),
        ]),
    ]),
    (8, "Measurement of Time and Motion", [
        ("Measuring time", [
            ("Simple pendulum", "A weight hanging from a string that swings to and fro; one full swing is an oscillation.", ["Linear, circular and oscillatory motion"]),
            ("Time period", "The time a pendulum takes for one oscillation; it is constant for a given length at a place.", ["Simple pendulum"]),
            ("SI unit of time", "The second, symbol s.", ["Time period"]),
        ]),
        ("Speed", [
            ("Speed", "Distance covered per unit time; average speed is total distance divided by total time.", ["SI unit of time", "Standard units of length"]),
            ("Uniform and non-uniform linear motion", "Moving along a straight line at a constant speed (uniform) or a changing speed (non-uniform).", ["Speed"]),
        ]),
    ]),
    (9, "Life Processes in Animals", [
        ("Nutrition in animals", [
            ("Life processes", "Nutrition, respiration, circulation, excretion and reproduction, which keep living beings alive.", ["Characteristics of living beings"]),
            ("Human digestive system", "The alimentary canal (mouth, oesophagus, stomach, small and large intestine, anus) with the liver and pancreas.", ["Life processes"]),
            ("Absorption of digested food", "Digested food is absorbed through the walls of the small intestine into the blood; the large intestine absorbs water.", ["Human digestive system"]),
            ("Digestion in ruminants", "Grass-eaters like cows swallow food partly chewed and later bring it back to the mouth to chew again.", ["Human digestive system"]),
        ]),
        ("Respiration in animals", [
            ("Breathing", "Taking air into the lungs (inhalation) and out (exhalation); a physical process.", ["Life processes"]),
            ("Exchange of gases in the lungs", "Oxygen and carbon dioxide are exchanged in the tiny air sacs of the lungs called alveoli.", ["Breathing"]),
            ("Respiration", "A chemical process that uses oxygen to break down glucose into carbon dioxide and water, releasing energy.", ["Breathing"]),
            ("Circulatory system", "The heart pumps blood through blood vessels, carrying oxygen and nutrients and removing waste.", ["Absorption of digested food", "Exchange of gases in the lungs"]),
            ("Breathing in different animals", "Animals have breathing organs suited to their habitat, like gills in fish and skin in earthworms.", ["Breathing", "Adaptation"]),
        ]),
    ]),
    (10, "Life Processes in Plants", [
        ("How plants make food", [
            ("Leaves as food factories", "Leaves make food for the whole plant.", ["Life processes"]),
            ("Photosynthesis", "Plants use carbon dioxide and water, with sunlight and chlorophyll, to make glucose and give out oxygen.", ["Leaves as food factories"]),
            ("Stomata", "Tiny pores on leaves through which oxygen and carbon dioxide are exchanged.", ["Photosynthesis"]),
        ]),
        ("Transport and respiration in plants", [
            ("Xylem and phloem", "Xylem carries water and minerals up from the roots; phloem carries food from the leaves to all parts.", ["Photosynthesis"]),
            ("Respiration in plants", "Plants break down glucose using oxygen to release energy and give out carbon dioxide.", ["Respiration", "Photosynthesis"]),
        ]),
    ]),
    (11, "Light: Shadows and Reflections", [
        ("How light travels", [
            ("Luminous and non-luminous objects", "Objects that give out their own light, like the Sun, and those that do not, like the Moon.", []),
            ("Light travels in a straight line", "Light moves in straight lines, which is why we cannot see round corners.", ["Luminous and non-luminous objects"]),
            ("Light through materials", "Light passes almost fully through transparent, partly through translucent, and not through opaque materials.", ["Transparent, translucent and opaque"]),
        ]),
        ("Shadows and images", [
            ("Shadow formation", "A shadow forms where an object blocks light; opaque objects make dark shadows.", ["Light travels in a straight line", "Light through materials"]),
            ("Reflection of light", "The change in direction of light when it falls on a mirror or shiny surface.", ["Light travels in a straight line"]),
            ("Image in a plane mirror", "Erect, the same size as the object, laterally inverted and not obtainable on a screen.", ["Reflection of light"]),
            ("Pinhole camera", "A box with a tiny hole that forms an inverted image of an object.", ["Light travels in a straight line"]),
            ("Periscope and kaleidoscope", "Devices that use mirrors to see over obstacles or make repeating patterns.", ["Reflection of light"]),
        ]),
    ]),
    (12, "Earth, Moon, and the Sun", [
        ("Motions of the Earth", [
            ("Rotation of the Earth", "The Earth spins on its axis from west to east in about 24 hours, causing day and night.", ["Planets"]),
            ("Revolution of the Earth", "The Earth goes around the Sun in nearly one year.", ["Planets"]),
            ("Seasons", "Seasons happen because the Earth's axis is tilted and the Earth is round.", ["Revolution of the Earth"]),
        ]),
        ("Eclipses", [
            ("Solar eclipse", "The Moon comes between the Sun and the Earth and blocks sunlight from reaching the Earth.", ["Satellites and the Moon", "Shadow formation"]),
            ("Lunar eclipse", "The Earth comes between the Sun and the Moon and blocks sunlight from reaching the Moon.", ["Satellites and the Moon", "Shadow formation"]),
        ]),
    ]),
]
