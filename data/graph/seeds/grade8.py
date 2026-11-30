"""Grade 8 (Curiosity). Written by hand from each chapter's sections and 'Snapshots' summary."""

CHAPTERS = [
    (1, "Exploring the Investigative World of Science", [
        ("Investigating like a scientist", [
            ("Scientific investigation", "Finding answers by planning fair tests, changing one thing at a time, observing carefully and recording results.", ["Steps of a scientific enquiry"]),
        ]),
    ]),
    (2, "The Invisible Living World: Beyond Our Naked Eye", [
        ("Cells", [
            ("Cell", "The basic unit of life; every living body is made of cells.", []),
            ("Parts of a cell", "A typical cell has a cell membrane, cytoplasm and a nucleus; plant, fungal and bacterial cells also have a cell wall.", ["Cell"]),
            ("Shape and size of cells", "Cells differ in shape and size, and their shape suits the job they do.", ["Cell"]),
            ("Levels of organisation", "Cells form tissues, tissues form organs, organs form organ systems, which make an organism.", ["Cell"]),
        ]),
        ("Microorganisms", [
            ("Microorganisms", "Living things too small to see with the unaided eye; they can be unicellular or multicellular.", ["Cell"]),
            ("Bacteria, fungi, protozoa and viruses", "Kinds of microbes; viruses differ because they reproduce only inside a host.", ["Microorganisms"]),
            ("Microbes as decomposers", "Some microbes break down plant and animal waste into simple substances and clean the environment.", ["Microorganisms"]),
            ("Nitrogen fixation by microbes", "Microbes in root nodules of legumes trap nitrogen from air and make soil fertile.", ["Microorganisms"]),
            ("Microorganisms and food", "Yeast and bacteria are used to make bread, curd and other foods.", ["Microorganisms"]),
        ]),
    ]),
    (3, "Health: The Ultimate Treasure", [
        ("Staying healthy", [
            ("Health", "Being well in body, mind and social life, not just free of disease.", []),
            ("Healthy lifestyle", "Good food, exercise, sleep, hygiene and a clean surroundings keep us healthy.", ["Health", "Balanced diet"]),
            ("Symptoms of illness", "Signs such as fever, pain or tiredness that tell us we are unwell.", ["Health"]),
        ]),
        ("Diseases", [
            ("Communicable diseases", "Diseases caused by microbes that spread from person to person, through air, water, food or insects, such as flu and malaria.", ["Microorganisms"]),
            ("Non-communicable diseases", "Diseases that do not spread from person to person, such as diabetes and asthma, often linked to lifestyle.", ["Health"]),
            ("Prevention and treatment of diseases", "Vaccines, clean water, mosquito control and timely treatment prevent and control diseases.", ["Communicable diseases", "Non-communicable diseases"]),
        ]),
    ]),
    (4, "Electricity: Magnetic and Heating Effects", [
        ("Effects of electric current", [
            ("Magnetic effect of electric current", "A wire carrying current produces a magnetic field around it and deflects a compass.", ["Electric circuit", "Magnetic compass"]),
            ("Electromagnet", "A current-carrying coil, usually with an iron core, that acts as a magnet only while current flows.", ["Magnetic effect of electric current"]),
            ("Heating effect of electric current", "A conductor gets hot when current flows through it, as in heaters and irons.", ["Electric circuit"]),
        ]),
        ("Sources of current", [
            ("Voltaic cell", "A cell in which a chemical reaction between metals and a solution called the electrolyte produces current.", ["Electric cell and battery"]),
            ("Dry cells and rechargeable batteries", "Dry cells are portable cells with a paste inside; rechargeable batteries can be charged and used again.", ["Voltaic cell"]),
        ]),
    ]),
    (5, "Exploring Forces", [
        ("Force", [
            ("Force", "A push or pull on an object resulting from its interaction with another object; measured in newtons (N).", []),
            ("Effects of force", "A force can change an object's speed, its direction of motion, or its shape.", ["Force"]),
        ]),
        ("Types of forces", [
            ("Contact forces", "Forces that act by touching, such as muscular force and friction.", ["Force"]),
            ("Friction", "A force that opposes an object moving or trying to move over a surface.", ["Contact forces"]),
            ("Non-contact forces", "Forces that act without touching: magnetic, electrostatic and gravitational forces.", ["Force"]),
            ("Gravitational force", "The force with which the Earth pulls objects towards itself; it always attracts.", ["Non-contact forces"]),
        ]),
        ("Weight and floating", [
            ("Weight", "The force with which the Earth pulls an object; it can change from place to place while mass stays the same.", ["Gravitational force", "Matter, mass and volume"]),
            ("Upthrust", "The upward force a liquid applies on an object placed in it, also called buoyant force.", ["Force", "Floating and sinking"]),
        ]),
    ]),
    (6, "Pressure, Winds, Storms, and Cyclones", [
        ("Pressure", [
            ("Pressure", "Force per unit area, measured in pascal (N/m²).", ["Force"]),
            ("Pressure in liquids and gases", "Liquids and gases press on the walls of their container; water pressure grows with depth.", ["Pressure"]),
            ("Atmospheric pressure", "The pressure exerted by the air around us.", ["Pressure in liquids and gases"]),
        ]),
        ("Wind and storms", [
            ("Formation of wind", "Warm air rises and makes low pressure; cooler air from high pressure moves in, causing wind.", ["Atmospheric pressure", "Convection"]),
            ("Thunderstorms and lightning", "Moist air and strong winds build charges in clouds; their discharge is lightning, from which lightning conductors protect buildings.", ["Formation of wind"]),
            ("Cyclones", "Huge storms with very low pressure at the centre and strong winds, tracked by the India Meteorological Department.", ["Formation of wind"]),
        ]),
    ]),
    (7, "Particulate Nature of Matter", [
        ("Particles of matter", [
            ("Particles of matter", "Matter is made of extremely small particles held together by forces of attraction.", ["Matter, mass and volume"]),
            ("Interparticle attraction and space", "Attraction between particles is strongest in solids and weakest in gases; space between them is the reverse.", ["Particles of matter"]),
        ]),
        ("States of matter", [
            ("Solid state", "Strong attraction and little space give solids a fixed shape and volume.", ["Interparticle attraction and space"]),
            ("Liquid state", "Particles can move within the liquid, so liquids have a fixed volume but no fixed shape.", ["Interparticle attraction and space"]),
            ("Gaseous state", "Particles move freely with large spaces, so gases have no fixed shape or volume.", ["Interparticle attraction and space"]),
        ]),
    ]),
    (8, "Nature of Matter: Elements, Compounds, and Mixtures", [
        ("Mixtures", [
            ("Mixtures and their components", "Substances mixed together that keep their own properties and do not react; air is a mixture.", ["Mixture"]),
            ("Uniform and non-uniform mixtures", "Mixtures with the same composition throughout (like salt water) and those without (like sand in water).", ["Mixtures and their components"]),
        ]),
        ("Pure substances", [
            ("Pure substance", "A substance made of only one kind of particle.", ["Particles of matter"]),
            ("Elements", "The simplest substances, which cannot be broken down further; the building blocks of matter.", ["Pure substance"]),
            ("Compounds", "Substances made of two or more elements joined chemically in a fixed ratio, with new properties.", ["Elements"]),
            ("Minerals", "Natural solid substances in the Earth with a fixed chemical composition, mostly compounds.", ["Compounds"]),
        ]),
    ]),
    (9, "The Amazing World of Solutes, Solvents, and Solutions", [
        ("Solutions", [
            ("Solute, solvent and solution", "A solution is a uniform mixture; the substance dissolved is the solute and the one it dissolves in is the solvent.", ["Uniform and non-uniform mixtures", "Soluble and insoluble substances"]),
            ("Saturated and unsaturated solutions", "A saturated solution can dissolve no more solute at that temperature; an unsaturated one can.", ["Solute, solvent and solution"]),
            ("Solubility", "The most solute that dissolves in 100 mL of solvent at a temperature; it rises with temperature for solids and falls for gases.", ["Saturated and unsaturated solutions"]),
        ]),
        ("Density", [
            ("Density", "Mass per unit volume of a substance (density = mass ÷ volume).", ["Matter, mass and volume"]),
            ("Floating, sinking and density", "Objects less dense than water float and denser ones sink; ice floats because it is less dense than water.", ["Density", "Upthrust"]),
            ("Effect of temperature and pressure on density", "Heating usually lowers density, so hot air rises; pressure raises the density of gases much more than of liquids or solids.", ["Density", "Particles of matter"]),
        ]),
    ]),
    (10, "Light: Mirrors and Lenses", [
        ("Mirrors", [
            ("Spherical mirrors", "Curved mirrors that are concave (curving in) or convex (curving out).", ["Reflection of light"]),
            ("Images formed by mirrors", "Images can be upright or inverted, larger or smaller, and real (on a screen) or virtual.", ["Spherical mirrors", "Image in a plane mirror"]),
            ("Laws of reflection", "The angle of incidence equals the angle of reflection, and the incident ray, reflected ray and normal lie in one plane.", ["Reflection of light"]),
        ]),
        ("Lenses", [
            ("Convex and concave lenses", "A convex lens is thicker in the middle and converges light; a concave lens is thinner in the middle and spreads it.", ["Light through materials"]),
            ("Uses of lenses", "Lenses are used in spectacles, cameras and magnifying glasses; never look at the Sun through one.", ["Convex and concave lenses"]),
        ]),
    ]),
    (11, "Keeping Time with the Skies", [
        ("The Moon", [
            ("Phases of the Moon", "The lit part of the Moon we see changes from new Moon to full Moon and back in about a month as it goes around the Earth.", ["Satellites and the Moon"]),
        ]),
        ("Calendars", [
            ("Lunar, solar and luni-solar calendars", "Calendars that follow the Moon's phases, the Sun and seasons, or both.", ["Phases of the Moon", "Revolution of the Earth"]),
            ("Indian National Calendar", "India's official calendar, a solar calendar based on the Saka era.", ["Lunar, solar and luni-solar calendars"]),
            ("Artificial satellites", "Human-made satellites launched from the Earth for communication, weather and space science.", ["Satellites and the Moon"]),
        ]),
    ]),
    (12, "How Nature Works in Harmony", [
        ("Ecosystems", [
            ("Biotic and abiotic components", "The living parts of a habitat (plants, animals, microbes) and the non-living parts (air, water, soil, temperature).", ["Habitat"]),
            ("Ecosystem", "The living and non-living parts of an area interacting together, on land or in water.", ["Biotic and abiotic components"]),
        ]),
        ("Who eats whom", [
            ("Producers, consumers and decomposers", "Plants make food; consumers eat plants or animals; decomposers break down dead matter and recycle nutrients.", ["Ecosystem", "Photosynthesis"]),
            ("Food chains and food webs", "A food chain shows who eats whom; a food web shows how chains connect.", ["Producers, consumers and decomposers"]),
            ("Trophic levels", "The positions organisms occupy in a food chain.", ["Food chains and food webs"]),
            ("Mutualism, commensalism and parasitism", "Relationships where both benefit, one benefits and the other is unaffected, or one benefits and the other is harmed.", ["Ecosystem"]),
        ]),
        ("Caring for ecosystems", [
            ("Ecosystem services", "Clean air, water, food, medicine and a steady climate that ecosystems provide.", ["Ecosystem"]),
            ("Threats to ecosystems and conservation", "Pollution, deforestation and invasive species harm ecosystems; national parks and sanctuaries protect them.", ["Ecosystem services", "Protecting biodiversity"]),
        ]),
    ]),
    (13, "Our Home: Earth, a Unique Life Sustaining Planet", [
        ("Why Earth supports life", [
            ("Habitable zone", "Earth orbits the Sun at a distance where water can stay liquid, also called the Goldilocks zone.", ["Planets", "Three states of water"]),
            ("Earth's gravity, ozone and magnetic field", "Gravity holds the atmosphere, ozone blocks harmful ultraviolet rays, and the magnetic field shields Earth from high-energy particles.", ["Gravitational force", "Habitable zone"]),
            ("Spheres of the Earth", "The atmosphere, hydrosphere, geosphere and biosphere interact to sustain life.", ["Natural resources"]),
        ]),
        ("Continuity of life", [
            ("Asexual and sexual reproduction", "In asexual reproduction one parent makes exact copies; sexual reproduction lets new features appear in offspring.", ["Life cycle of animals"]),
            ("Threats to life on Earth", "Climate change, biodiversity loss and pollution threaten life on Earth.", ["Spheres of the Earth", "Threats to ecosystems and conservation"]),
        ]),
    ]),
]
