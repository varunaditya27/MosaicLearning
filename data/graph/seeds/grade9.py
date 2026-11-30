"""Grade 9 (Exploration). Written by hand from each chapter's sections and 'At a Glance' or review questions."""

CHAPTERS = [
    (1, "Exploration: Entering the World of Secondary Science", [
        ("How scientists model the world", [
            ("Models and approximations in science", "Scientists study complex nature by making simple models and approximations, then testing and improving them.", ["Scientific investigation"]),
        ]),
    ]),
    (2, "Cell: The Building Block of Life", [
        ("Structure of a cell", [
            ("Studying cells with a microscope", "Cells are seen with microscopes, which magnify them using lenses.", ["Cell", "Convex and concave lenses"]),
            ("Cell membrane", "The thin outer layer of every cell that controls what enters and leaves; water moves across it by osmosis.", ["Parts of a cell"]),
            ("Cell wall", "A rigid outer covering outside the membrane in plant, fungal and bacterial cells that gives shape and strength.", ["Parts of a cell"]),
            ("Prokaryotic and eukaryotic cells", "Prokaryotic cells (bacteria) have no well-defined nucleus; eukaryotic cells have a nucleus and membrane-bound organelles.", ["Parts of a cell"]),
            ("Cell organelles", "Parts inside a cell with their own jobs: nucleus, mitochondria, endoplasmic reticulum, Golgi apparatus, vacuoles and plastids.", ["Prokaryotic and eukaryotic cells"]),
        ]),
        ("Growth of cells", [
            ("Cell division", "One cell divides to make new cells, for growth and to replace old cells.", ["Cell organelles"]),
            ("Cell theory", "All living things are made of cells, the cell is the basic unit of life, and new cells come from existing cells.", ["Cell", "Cell division"]),
        ]),
    ]),
    (3, "Tissues in Action", [
        ("Plant tissues", [
            ("Tissue", "A group of similar cells that work together to do one job.", ["Levels of organisation"]),
            ("Meristematic tissue", "Dividing plant tissue at tips (length), sides (girth) and nodes, with thin-walled cells and a large nucleus.", ["Tissue", "Cell division"]),
            ("Permanent tissues in plants", "Tissues that have stopped dividing, such as epidermis for protection and xylem and phloem for transport.", ["Meristematic tissue", "Xylem and phloem"]),
        ]),
        ("Animal tissues", [
            ("Epithelial tissue", "Tissue that covers and lines body parts; thin layers allow quick exchange of materials.", ["Tissue"]),
            ("Connective tissue", "Tissue such as bone, cartilage, tendons, ligaments and blood that supports and connects body parts.", ["Tissue"]),
            ("Muscular tissue", "Tissue that contracts to cause movement: skeletal (voluntary), smooth and cardiac muscle.", ["Tissue"]),
            ("Nervous tissue", "Tissue made of neurons that senses and carries messages around the body.", ["Tissue"]),
        ]),
        ("Movement", [
            ("Musculoskeletal system", "Bones, muscles, tendons and ligaments working together to support and move the body.", ["Connective tissue", "Muscular tissue"]),
            ("Joints", "Places where bones meet: ball and socket, hinge, pivot and fixed joints.", ["Musculoskeletal system"]),
        ]),
    ]),
    (4, "Describing Motion Around Us", [
        ("Motion in a straight line", [
            ("Distance and displacement", "Distance is the total path length; displacement is the straight-line change in position with direction.", ["Reference point and position"]),
            ("Average speed and velocity", "Average speed is distance ÷ time; average velocity is displacement ÷ time.", ["Speed", "Distance and displacement"]),
            ("Acceleration", "The rate of change of velocity.", ["Average speed and velocity"]),
        ]),
        ("Graphs and equations", [
            ("Position-time and velocity-time graphs", "Graphs whose slopes give velocity (position-time) and acceleration (velocity-time).", ["Average speed and velocity", "Acceleration"]),
            ("Kinematic equations", "Equations linking initial and final velocity, acceleration, time and displacement for constant acceleration.", ["Acceleration"]),
            ("Uniform circular motion", "Motion in a circle at a constant speed, where the direction keeps changing, so it is accelerated.", ["Acceleration", "Linear, circular and oscillatory motion"]),
        ]),
    ]),
    (5, "Exploring Mixtures and their Separation", [
        ("Kinds of mixtures", [
            ("Homogeneous and heterogeneous mixtures", "Mixtures with the same composition throughout and those with visible separate parts.", ["Uniform and non-uniform mixtures"]),
            ("Concentration of a solution", "How much solute is in a given amount of solution, such as mass by mass percentage.", ["Solute, solvent and solution"]),
            ("Suspensions and colloids", "Suspensions have particles that settle; colloids have particles that do not settle but scatter light.", ["Homogeneous and heterogeneous mixtures"]),
            ("Tyndall effect", "Scattering of a light beam by colloid particles, which makes the beam's path visible.", ["Suspensions and colloids"]),
        ]),
        ("Separating mixtures", [
            ("Crystallisation", "Getting a pure solid from its saturated solution as crystals.", ["Saturated and unsaturated solutions"]),
            ("Distillation", "Separating liquids by boiling and condensing, using their different boiling points.", ["Evaporation", "Condensation"]),
            ("Paper chromatography", "Separating coloured components, such as dyes in ink, as they move at different speeds up paper.", ["Homogeneous and heterogeneous mixtures"]),
            ("Separating immiscible liquids and sublimation", "Oil and water are separated with a separating funnel; a substance like naphthalene is separated by sublimation.", ["Homogeneous and heterogeneous mixtures"]),
        ]),
    ]),
    (6, "How Forces Affect Motion", [
        ("Forces", [
            ("Balanced and unbalanced forces", "Balanced forces cancel and cause no change in motion; an unbalanced (net) force changes motion.", ["Effects of force"]),
            ("Friction and motion", "Friction opposes motion between surfaces and is both useful and a nuisance.", ["Friction"]),
        ]),
        ("Newton's laws", [
            ("Newton's first law of motion", "An object stays at rest or keeps moving uniformly in a straight line unless a net force acts on it (inertia).", ["Balanced and unbalanced forces"]),
            ("Newton's second law of motion", "The acceleration of an object is in the direction of the net force and equals force divided by mass (F = ma).", ["Newton's first law of motion", "Acceleration"]),
            ("Newton's third law of motion", "When one object pushes another, the second pushes back with an equal and opposite force.", ["Force"]),
            ("Forces on a system of objects", "Forces inside a system cancel out, so only outside forces change the motion of the whole system.", ["Newton's second law of motion", "Newton's third law of motion"]),
        ]),
    ]),
    (7, "Work, Energy, and Simple Machines", [
        ("Work and energy", [
            ("Work", "Work is done when a force moves an object in the direction of the force; work = force × displacement, in joules.", ["Force", "Distance and displacement"]),
            ("Energy", "The capacity to do work.", ["Work"]),
            ("Work-energy theorem", "The work done on an object equals the change in its energy.", ["Work", "Energy"]),
            ("Kinetic energy", "Energy an object has because of its motion.", ["Energy"]),
            ("Potential energy", "Energy stored because of an object's position or deformation.", ["Energy", "Gravitational force"]),
            ("Conservation of mechanical energy", "Without friction, kinetic plus potential energy stays the same as one changes into the other.", ["Kinetic energy", "Potential energy"]),
            ("Power", "The rate at which work is done, measured in watts.", ["Work"]),
        ]),
        ("Simple machines", [
            ("Simple machines", "Devices like the lever, pulley and inclined plane that make work easier by changing the size or direction of force, without reducing total work.", ["Work"]),
        ]),
    ]),
    (8, "Journey Inside the Atom", [
        ("Models of the atom", [
            ("Atomic models", "Ideas of the atom changed from Dalton's indivisible atom to Thomson's plum pudding, Rutherford's nucleus and Bohr's fixed orbits.", ["Elements"]),
            ("Subatomic particles", "Atoms contain protons and neutrons in the nucleus and electrons around it.", ["Atomic models"]),
        ]),
        ("Describing atoms", [
            ("Symbols of elements", "Short codes of one or two letters for elements, such as H for hydrogen and Na for sodium.", ["Elements"]),
            ("Atomic number and mass number", "Atomic number is the number of protons; mass number is protons plus neutrons.", ["Subatomic particles"]),
            ("Electronic configuration", "How electrons are arranged in shells around the nucleus, such as 2, 8, 1 for sodium.", ["Atomic number and mass number"]),
            ("Valency", "The combining capacity of an atom, decided by its outermost electrons.", ["Electronic configuration"]),
            ("Isotopes and isobars", "Isotopes have the same atomic number but different mass numbers; isobars have the same mass number but different atomic numbers.", ["Atomic number and mass number"]),
        ]),
    ]),
    (9, "Atomic Foundations of Matter", [
        ("Laws of chemical combination", [
            ("Law of conservation of mass", "In a chemical reaction mass is neither created nor destroyed.", ["Chemical change"]),
            ("Law of constant proportions", "A compound always has its elements in the same proportion by mass.", ["Compounds"]),
            ("Dalton's atomic theory", "Matter is made of atoms that combine in fixed ratios, explaining the laws of chemical combination.", ["Law of conservation of mass", "Law of constant proportions"]),
        ]),
        ("How atoms combine", [
            ("Covalent bond", "A bond formed when atoms share electrons.", ["Valency"]),
            ("Ionic bond", "A bond formed when electrons are transferred, making positive and negative ions that attract.", ["Valency"]),
            ("Chemical formulae", "Formulae written from valencies that show which atoms and how many make up a compound.", ["Valency", "Symbols of elements"]),
            ("Properties of ionic and covalent compounds", "Ionic compounds usually have high melting points and conduct electricity when molten or dissolved; covalent ones usually do not.", ["Covalent bond", "Ionic bond"]),
            ("Molecular mass and formula unit mass", "The sum of the atomic masses of all atoms in a molecule or formula unit.", ["Chemical formulae"]),
        ]),
    ]),
    (10, "Sound Waves: Characteristics and Applications", [
        ("Sound and its travel", [
            ("Production of sound", "Sound is produced by vibrating objects, such as a tuning fork.", ["Linear, circular and oscillatory motion"]),
            ("Propagation of sound", "Sound is a longitudinal wave of compressions and rarefactions that needs a medium; the particles only vibrate about their place.", ["Production of sound", "Particles of matter"]),
        ]),
        ("Characteristics of sound", [
            ("Wavelength, frequency and time period", "Wavelength is the distance between two compressions; frequency is oscillations per second (hertz); time period is the time for one oscillation.", ["Propagation of sound"]),
            ("Amplitude and intensity", "Amplitude is the biggest change in density in a wave; intensity is sound energy through a unit area per second.", ["Propagation of sound"]),
            ("Speed of sound", "The distance a crest travels in unit time; it differs in solids, liquids and gases.", ["Wavelength, frequency and time period"]),
            ("Range of hearing", "Humans hear about 20 Hz to 20 kHz; below is infrasonic and above is ultrasonic.", ["Wavelength, frequency and time period"]),
        ]),
        ("Reflection of sound", [
            ("Echo and reverberation", "Reflected sound heard separately is an echo; many quick reflections that persist cause reverberation.", ["Speed of sound"]),
            ("Echolocation and uses of ultrasound", "Bats and dolphins locate objects by reflected ultrasound, also used in sonar and medical scans.", ["Echo and reverberation", "Range of hearing"]),
        ]),
    ]),
    (11, "Reproduction: How Life Continues", [
        ("Asexual reproduction", [
            ("Asexual reproduction methods", "Single-parent reproduction such as fission, budding and spore formation, making copies of the parent.", ["Asexual and sexual reproduction"]),
            ("Vegetative propagation", "New plants grown from roots, stems or leaves of a parent plant.", ["Asexual reproduction methods"]),
        ]),
        ("Sexual reproduction in plants", [
            ("Meiosis and variation", "A cell division that halves the number of chromosomes in reproductive cells and creates variation.", ["Cell division", "Asexual and sexual reproduction"]),
            ("Pollination", "Transfer of pollen from anther to stigma, by self-pollination or cross-pollination with the help of wind, water or animals.", ["Life cycle of a plant"]),
            ("Fertilisation and seed formation", "The male and female cells fuse to form a zygote, which grows into a seed inside the fruit.", ["Pollination", "Meiosis and variation"]),
        ]),
        ("Reproduction in animals and humans", [
            ("Sexual reproduction in animals", "A sperm fertilises an egg inside or outside the body to form a zygote that grows into an embryo.", ["Meiosis and variation"]),
            ("Human reproductive system", "Male organs make sperm and female organs make eggs and support a growing baby.", ["Puberty"]),
            ("Menstrual cycle, pregnancy and childbirth", "An unfertilised egg leads to menstruation; a fertilised egg attaches to the uterus and grows into a baby.", ["Human reproductive system", "Menstruation"]),
        ]),
    ]),
    (12, "Patterns in Life: Diversity and Classification", [
        ("Why classify", [
            ("Biodiversity hotspot", "A region with very many species found nowhere else, under threat; India has several.", ["Biodiversity"]),
            ("Basis of classification", "Organisms are grouped by features such as cell type, body organisation and mode of nutrition.", ["Grouping living things", "Prokaryotic and eukaryotic cells"]),
        ]),
        ("The five kingdoms", [
            ("Five kingdom classification", "Monera, Protista, Fungi, Plantae and Animalia; viruses are kept outside.", ["Basis of classification"]),
            ("Hierarchy of classification", "Groups from kingdom down to species, each smaller and more alike.", ["Five kingdom classification"]),
            ("Binomial nomenclature", "Each species gets a two-part scientific name: genus and species, such as Homo sapiens.", ["Hierarchy of classification"]),
        ]),
        ("Evidence and threats", [
            ("Fossils as evidence", "Remains of past organisms in rocks that show how life changed over time.", ["Five kingdom classification"]),
            ("Biodiversity under threat", "Habitat loss, pollution and over-use are reducing the variety of life.", ["Biodiversity hotspot", "Threats to ecosystems and conservation"]),
        ]),
    ]),
    (13, "Earth as a System: Energy, Matter, and Life", [
        ("Uneven heating of the Earth", [
            ("Uneven heating of the Earth", "Places get different amounts of sunlight because of latitude and the Earth's round shape, and the atmosphere changes how much reaches the ground.", ["Seasons", "Radiation"]),
            ("Local and planetary winds", "Uneven heating creates winds from local breezes to large planetary wind belts.", ["Uneven heating of the Earth", "Formation of wind"]),
            ("Ocean currents", "Large movements of ocean water driven by winds and uneven heating, which carry heat around the Earth.", ["Uneven heating of the Earth"]),
        ]),
        ("Cycles of matter", [
            ("Biogeochemical cycles", "Matter such as water, carbon, nitrogen and oxygen moves in cycles between living things and the environment.", ["Spheres of the Earth"]),
            ("Carbon cycle", "Carbon moves between air, living things, oceans and rocks through photosynthesis, respiration and burning.", ["Biogeochemical cycles", "Photosynthesis"]),
            ("Nitrogen cycle", "Nitrogen moves from air to soil by microbes and lightning, into living things, and back to air.", ["Biogeochemical cycles", "Nitrogen fixation by microbes"]),
            ("Oxygen cycle", "Oxygen is released by photosynthesis and used in respiration and burning.", ["Biogeochemical cycles", "Respiration"]),
            ("Human impact on Earth's processes", "Burning fuels, cutting forests and pollution change the Earth's cycles and climate.", ["Carbon cycle", "Threats to life on Earth"]),
        ]),
    ]),
]
