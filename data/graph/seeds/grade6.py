"""Grade 6 (Curiosity). Written by hand from each chapter's sections, keywords and summary.
Each chapter: (number, title, [(topic, [(concept, definition, [prerequisite concept names])])])."""

CHAPTERS = [
    (1, "The Wonderful World of Science", [
        ("How science works", [
            ("Science as a way of thinking", "Science is a way of understanding the world by observing, asking questions and finding answers.", []),
            ("Curiosity and questioning", "Asking 'why' and 'how' about things around us is where every scientific discovery begins.", []),
            ("Steps of a scientific enquiry", "Scientists observe, ask a question, guess a possible answer, test it with an experiment and draw a conclusion.", ["Curiosity and questioning"]),
        ]),
    ]),
    (2, "Diversity in the Living World", [
        ("Variety of life around us", [
            ("Biodiversity", "The large variety of plants and animals found in a region.", []),
            ("Grouping living things", "Arranging plants and animals into groups based on the features they share.", ["Biodiversity"]),
        ]),
        ("Grouping plants", [
            ("Herbs, shrubs and trees", "Plants grouped by height, type of stem and branching: small soft herbs, bushy shrubs and tall woody trees.", ["Grouping living things"]),
            ("Leaf venation", "The pattern of veins in a leaf: net-like (reticulate) or side by side (parallel).", []),
            ("Taproot and fibrous root", "A taproot has one main root with side roots; fibrous roots are many similar thin roots.", []),
            ("Monocots and dicots", "Plants whose seeds have one cotyledon (monocots) or two (dicots); monocots usually have parallel venation and fibrous roots, dicots reticulate venation and taproots.", ["Leaf venation", "Taproot and fibrous root"]),
        ]),
        ("Where living things live", [
            ("Habitat", "The place where a plant or animal lives and finds food, water, air and shelter.", []),
            ("Terrestrial and aquatic habitats", "Habitats on land (terrestrial) and in water (aquatic).", ["Habitat"]),
            ("Adaptation", "A special feature that helps a plant or animal survive in its habitat, such as a camel's long legs in the desert.", ["Habitat"]),
            ("Protecting biodiversity", "Keeping habitats such as forests and sacred groves safe so that plants and animals can survive.", ["Biodiversity", "Habitat"]),
        ]),
    ]),
    (3, "Mindful Eating: A Path to a Healthy Body", [
        ("Food and its components", [
            ("Food diversity and culinary practices", "What people eat and how they cook it differs from region to region and has changed over time.", []),
            ("Nutrients", "The components of food the body needs: carbohydrates, fats, proteins, vitamins and minerals, along with dietary fibre and water.", []),
            ("Carbohydrates and fats", "Nutrients that are the main sources of energy for the body.", ["Nutrients"]),
            ("Proteins", "Body-building nutrients needed for growth and repair.", ["Nutrients"]),
            ("Vitamins and minerals", "Nutrients needed in small amounts that keep the body healthy and protect it from disease.", ["Nutrients"]),
            ("Roughage", "Dietary fibre in food that gives no nutrients but helps the body get rid of undigested food.", ["Nutrients"]),
        ]),
        ("Testing food", [
            ("Tests for starch, fats and proteins", "Simple tests that show which nutrients a food has: iodine turns starch blue-black, fat leaves an oily patch on paper, and copper sulphate with caustic soda turns violet with protein.", ["Carbohydrates and fats", "Proteins"]),
        ]),
        ("Eating well", [
            ("Balanced diet", "A diet with all the nutrients in the right amounts, along with enough roughage and water.", ["Nutrients", "Roughage"]),
            ("Deficiency diseases", "Diseases caused by a lack of a nutrient over a long time, such as scurvy from too little vitamin C and rickets from too little vitamin D.", ["Vitamins and minerals"]),
            ("Millets", "Nutrient-rich cereals such as ragi, bajra and jowar, also called nutri-cereals.", ["Nutrients"]),
            ("Food miles", "The distance food travels from the farm to our plate; eating local food reduces it.", []),
        ]),
    ]),
    (4, "Exploring Magnets", [
        ("Magnets and materials", [
            ("Magnetic and non-magnetic materials", "Materials attracted to a magnet, such as iron, are magnetic; materials that are not, such as wood and plastic, are non-magnetic.", []),
            ("Poles of a magnet", "Every magnet has a north pole and a south pole, and they always exist in pairs.", ["Magnetic and non-magnetic materials"]),
        ]),
        ("Using magnets", [
            ("Magnetic compass", "A freely suspended magnet rests along the north-south direction; a compass uses this to find directions.", ["Poles of a magnet"]),
            ("Attraction and repulsion of magnets", "Unlike poles of two magnets attract each other and like poles repel each other.", ["Poles of a magnet"]),
            ("Care of magnets", "Magnets lose their magnetism when heated, dropped or hammered, so they are stored in pairs with unlike poles together.", ["Poles of a magnet"]),
        ]),
    ]),
    (5, "Measurement of Length and Motion", [
        ("Measuring length", [
            ("Measurement and units", "Measuring compares a quantity with a fixed amount called a unit.", []),
            ("Standard units of length", "Units everyone agrees on, such as the metre (SI unit), centimetre, millimetre and kilometre, unlike a handspan.", ["Measurement and units"]),
            ("Correct way of measuring length", "Place the scale along the object, start from a clear mark and read with the eye directly above the mark.", ["Standard units of length"]),
            ("Measuring a curved line", "A thread is laid along the curve and then straightened against a scale.", ["Correct way of measuring length"]),
        ]),
        ("Position and motion", [
            ("Reference point and position", "The position of an object is described by its distance and direction from a fixed reference point.", ["Standard units of length"]),
            ("Motion", "An object is in motion if its position changes with time with respect to a reference point.", ["Reference point and position"]),
            ("Linear, circular and oscillatory motion", "Motion along a straight line, along a circle, or to and fro about a point.", ["Motion"]),
        ]),
    ]),
    (6, "Materials Around Us", [
        ("Objects and materials", [
            ("Objects and materials", "Objects are made of one or more materials, and different materials can make objects with the same use.", []),
            ("Classification of materials", "Grouping materials by their similarities and differences in properties.", ["Objects and materials"]),
        ]),
        ("Properties of materials", [
            ("Lustrous and non-lustrous materials", "Materials with a shiny surface are lustrous; dull ones are non-lustrous.", ["Classification of materials"]),
            ("Hard and soft materials", "Materials that are difficult to compress or scratch are hard; those easily compressed are soft.", ["Classification of materials"]),
            ("Transparent, translucent and opaque", "Materials we can see through clearly, partly, or not at all.", ["Classification of materials"]),
            ("Soluble and insoluble substances", "Substances that dissolve in water are soluble; those that do not are insoluble.", ["Classification of materials"]),
            ("Floating and sinking", "Whether a material floats or sinks in water depends on how heavy it is for its size.", ["Classification of materials"]),
        ]),
        ("Matter", [
            ("Matter, mass and volume", "Anything that has mass and takes up space (volume) is matter.", ["Objects and materials"]),
        ]),
    ]),
    (7, "Temperature and its Measurement", [
        ("Temperature", [
            ("Hot and cold", "Touch tells us only roughly how hot or cold something is and can mislead us.", []),
            ("Temperature", "A measure of how hot or cold something is.", ["Hot and cold"]),
            ("Temperature scales", "Temperature is measured in degree Celsius, degree Fahrenheit or kelvin (the SI unit).", ["Temperature"]),
        ]),
        ("Thermometers", [
            ("Clinical thermometer", "A thermometer for body temperature, usually reading 35 °C to 42 °C; normal body temperature is about 37 °C.", ["Temperature scales"]),
            ("Laboratory thermometer", "A thermometer usually reading -10 °C to 110 °C, used for other objects, not the body.", ["Temperature scales"]),
            ("Air temperature", "Daily maximum and minimum air temperatures are measured and reported in weather reports.", ["Laboratory thermometer"]),
        ]),
    ]),
    (8, "A Journey through States of Water", [
        ("States of water", [
            ("Three states of water", "Water exists as solid ice, liquid water and gaseous water vapour.", []),
            ("Melting and freezing", "Ice turns into water when heated (melting); water turns into ice when cooled (freezing).", ["Three states of water"]),
            ("Evaporation", "Liquid water changing into water vapour; it is faster with more heat, wind, spread and dry air.", ["Three states of water"]),
            ("Condensation", "Water vapour changing into liquid water when it cools, as on a cold glass.", ["Evaporation"]),
            ("Humidity", "The amount of water vapour in the air; evaporation is slower when the air is humid.", ["Evaporation"]),
        ]),
        ("Water in nature", [
            ("Cooling effect of evaporation", "Evaporation takes heat from the surroundings, so it cools them, as in sweating or an earthen pot.", ["Evaporation"]),
            ("Water cycle", "The circulation of water between the Earth's surface and the atmosphere by evaporation, condensation into clouds and rain.", ["Evaporation", "Condensation"]),
        ]),
    ]),
    (9, "Methods of Separation in Everyday Life", [
        ("Why we separate", [
            ("Mixture", "A combination of two or more substances that can be separated.", []),
        ]),
        ("Separating solids", [
            ("Handpicking", "Separating solids by hand using differences in size, colour and shape.", ["Mixture"]),
            ("Threshing", "Beating the stalks to separate grains from them.", ["Mixture"]),
            ("Winnowing", "Separating lighter husk from heavier grains using wind or blowing air.", ["Mixture"]),
            ("Sieving", "Separating solids of different particle size with a sieve.", ["Mixture"]),
            ("Magnetic separation", "Separating magnetic from non-magnetic substances with a magnet.", ["Mixture", "Magnetic and non-magnetic materials"]),
        ]),
        ("Separating solids from liquids", [
            ("Sedimentation and decantation", "Heavier insoluble solids settle at the bottom (sedimentation) and the liquid is poured off (decantation).", ["Mixture"]),
            ("Filtration", "Separating insoluble solids from a liquid by passing it through a filter.", ["Mixture"]),
            ("Separation by evaporation", "Getting a dissolved solid back from a liquid by evaporating the liquid, as in making salt.", ["Mixture", "Evaporation"]),
            ("Churning", "Stirring curd fast to separate butter.", ["Mixture"]),
        ]),
    ]),
    (10, "Living Creatures: Exploring their Characteristics", [
        ("Living and non-living", [
            ("Characteristics of living beings", "Living beings move, eat, grow, breathe, excrete, respond to stimuli, reproduce and die.", []),
            ("Stimulus and response", "A change around a living being (stimulus) and its reaction to it (response).", ["Characteristics of living beings"]),
        ]),
        ("Life of plants", [
            ("Germination", "A seed sprouting into a seedling; it needs water, air and suitable light or dark.", ["Characteristics of living beings"]),
            ("Growth and movement in plants", "Roots generally grow downwards and shoots upwards.", ["Germination"]),
            ("Life cycle of a plant", "Seed, germination, growth, flowering and seed production, after which the cycle repeats.", ["Germination"]),
        ]),
        ("Life of animals", [
            ("Life cycle of animals", "An animal is born, grows and develops through stages into an adult, reproduces and finally dies.", ["Characteristics of living beings"]),
            ("Life cycle of a mosquito", "A mosquito passes through egg, larva, pupa and adult stages.", ["Life cycle of animals"]),
            ("Life cycle of a frog", "A frog passes through egg, tadpole, froglet and adult stages.", ["Life cycle of animals"]),
        ]),
    ]),
    (11, "Nature's Treasures", [
        ("Resources from nature", [
            ("Natural resources", "Materials from nature that we use, such as air, water, sunlight, forests, soil, rocks and minerals.", []),
            ("Air as a resource", "Air gives us the oxygen we breathe and lets us use wind energy.", ["Natural resources"]),
            ("Water as a resource", "Water is needed for drinking, farming and industry; rainwater harvesting helps save it.", ["Natural resources"]),
            ("Energy from the Sun", "The Sun gives heat and light for life and can be used for solar energy.", ["Natural resources"]),
            ("Forests", "Forests give food, wood and medicine, are home to animals, and are hard to regrow.", ["Natural resources"]),
            ("Soil, rocks and minerals", "Soil supports plants; rocks and minerals give materials for building and industry.", ["Natural resources"]),
        ]),
        ("Using resources wisely", [
            ("Fossil fuels", "Coal, petroleum and natural gas, formed from remains of living things over millions of years.", ["Natural resources"]),
            ("Renewable and non-renewable resources", "Resources that are replaced naturally (air, water) and those that take very long to form and can run out (coal, petroleum).", ["Natural resources", "Fossil fuels"]),
            ("Human-made resources", "Things people make from natural resources, such as machines and buildings.", ["Natural resources"]),
        ]),
    ]),
    (12, "Beyond Earth", [
        ("The night sky", [
            ("Stars and constellations", "Groups of stars that appear to form patterns in the sky, such as Orion.", []),
            ("Pole Star", "A star that appears nearly fixed in the north, so it helps find the north direction.", ["Stars and constellations"]),
        ]),
        ("Our Solar System", [
            ("The Sun as a star", "The Sun is a star that produces heat and light.", ["Stars and constellations"]),
            ("Planets", "Large, nearly round objects that revolve around the Sun; there are eight, from Mercury to Neptune.", ["The Sun as a star"]),
            ("Satellites and the Moon", "Objects that move around planets; the Moon is Earth's natural satellite and goes around it in about 27 days.", ["Planets"]),
            ("Solar System", "The Sun, the eight planets, their moons, asteroids and comets together.", ["Planets", "Satellites and the Moon"]),
        ]),
        ("Beyond the Solar System", [
            ("Milky Way Galaxy", "The huge group of stars, gas and dust our Solar System belongs to.", ["Solar System"]),
            ("Universe", "Everything that exists, including all galaxies.", ["Milky Way Galaxy"]),
        ]),
    ]),
]
