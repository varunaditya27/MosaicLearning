"""Grade 10 (Science). Written by hand from each chapter's sections and 'What you have learnt' summary."""

CHAPTERS = [
    (1, "Chemical Reactions and Equations", [
        ("Chemical equations", [
            ("Chemical equation", "A symbolic way to show the reactants, products and their physical states in a reaction.", ["Chemical change", "Chemical formulae"]),
            ("Balanced chemical equation", "An equation with the same number of each kind of atom on both sides.", ["Chemical equation", "Law of conservation of mass"]),
        ]),
        ("Types of reactions", [
            ("Combination and decomposition reactions", "Two or more substances join into one (combination); one substance breaks into two or more (decomposition).", ["Chemical equation"]),
            ("Exothermic and endothermic reactions", "Reactions that give out heat and those that take in energy.", ["Chemical equation"]),
            ("Displacement and double displacement reactions", "One element replaces another in a compound; or two compounds exchange ions, sometimes forming a precipitate.", ["Chemical equation", "Ionic bond"]),
            ("Oxidation and reduction", "Oxidation is gain of oxygen or loss of hydrogen; reduction is loss of oxygen or gain of hydrogen.", ["Chemical equation"]),
        ]),
        ("Effects in daily life", [
            ("Corrosion and rancidity", "Metals are slowly eaten by air and moisture (corrosion); fats and oils go stale when oxidised (rancidity).", ["Oxidation and reduction", "Rusting and corrosion"]),
        ]),
    ]),
    (2, "Acids, Bases and Salts", [
        ("Acids and bases", [
            ("Indicators for acids and bases", "Dyes such as litmus, phenolphthalein and methyl orange, and olfactory indicators, that show acids and bases.", ["Acid-base indicator"]),
            ("Reactions of acids and bases", "Acids react with metals to give hydrogen and with carbonates to give carbon dioxide; acids and bases neutralise each other.", ["Neutralisation", "Chemical equation"]),
            ("Hydrogen and hydroxide ions", "Acids give H+ ions and bases give OH- ions in water, which is why their solutions conduct electricity.", ["Reactions of acids and bases", "Ionic bond"]),
        ]),
        ("Strength of acids and bases", [
            ("pH scale", "A scale from 0 to 14 measuring hydrogen ion concentration: 7 is neutral, below is acidic, above is basic.", ["Hydrogen and hydroxide ions"]),
            ("Importance of pH in daily life", "Living things need a narrow pH range, for example in digestion, tooth decay and soil.", ["pH scale"]),
        ]),
        ("Salts", [
            ("Salts and their families", "Salts form from acids and bases and are grouped by shared ions; salt solutions can be acidic, basic or neutral.", ["Reactions of acids and bases"]),
            ("Chemicals from common salt", "Sodium hydroxide, bleaching powder, baking soda and washing soda are made from common salt.", ["Salts and their families"]),
            ("Water of crystallisation", "A fixed number of water molecules in one formula unit of a salt crystal, as in blue copper sulphate.", ["Salts and their families"]),
        ]),
    ]),
    (3, "Metals and Non-metals", [
        ("Properties", [
            ("Physical properties of metals and non-metals", "Metals are lustrous, malleable, ductile and good conductors; non-metals generally are not, with exceptions such as graphite.", ["Malleability and ductility", "Conduction of heat and electricity in metals"]),
            ("Chemical properties of metals", "Metals react with oxygen, water, acids and solutions of other metals' salts.", ["Metal and non-metal oxides"]),
            ("Reactivity series", "A list of metals from most to least reactive, based on displacement reactions.", ["Chemical properties of metals", "Displacement and double displacement reactions"]),
            ("Ionic compounds", "Compounds formed when metals give electrons to non-metals; they have high melting points and conduct when molten.", ["Ionic bond", "Properties of ionic and covalent compounds"]),
        ]),
        ("Getting metals", [
            ("Extraction of metals", "Ores are enriched, then reduced by heating, by roasting or calcination and reduction, or by electrolysis, depending on reactivity.", ["Reactivity series", "Oxidation and reduction"]),
            ("Refining of metals", "Purifying an impure metal, often by electrolysis.", ["Extraction of metals"]),
            ("Prevention of corrosion", "Painting, oiling, galvanising and alloying protect metals from corrosion.", ["Corrosion and rancidity"]),
        ]),
    ]),
    (4, "Carbon and its Compounds", [
        ("Bonding in carbon", [
            ("Covalent bonding in carbon", "Carbon shares electrons to form covalent bonds because it has four outer electrons (tetravalency).", ["Covalent bond"]),
            ("Catenation and versatility of carbon", "Carbon atoms join to each other in chains, branches and rings, giving a huge number of compounds.", ["Covalent bonding in carbon"]),
            ("Saturated and unsaturated compounds", "Carbon compounds with only single bonds and those with double or triple bonds.", ["Covalent bonding in carbon"]),
            ("Functional groups and homologous series", "Groups such as alcohol and carboxylic acid give compounds their properties; a homologous series has the same group on longer chains.", ["Catenation and versatility of carbon"]),
            ("Nomenclature of carbon compounds", "Naming carbon compounds from the number of carbons and the functional group.", ["Functional groups and homologous series"]),
        ]),
        ("Reactions and important compounds", [
            ("Reactions of carbon compounds", "Combustion, oxidation, addition and substitution reactions of carbon compounds.", ["Saturated and unsaturated compounds", "Combustion"]),
            ("Ethanol and ethanoic acid", "Two everyday carbon compounds: ethanol (alcohol) and ethanoic acid (vinegar).", ["Functional groups and homologous series"]),
            ("Soaps and detergents", "Molecules with an oil-loving and a water-loving end that surround oily dirt so water can wash it away.", ["Functional groups and homologous series"]),
        ]),
    ]),
    (5, "Life Processes", [
        ("Nutrition", [
            ("Maintenance by life processes", "Living things need nutrition, respiration, transport and excretion to keep their bodies working.", ["Life processes"]),
            ("Autotrophic and heterotrophic nutrition", "Making food from simple materials using energy like sunlight, or taking in food made by others.", ["Photosynthesis", "Maintenance by life processes"]),
            ("Nutrition in human beings", "Food is broken down step by step in the alimentary canal and absorbed in the small intestine.", ["Human digestive system", "Autotrophic and heterotrophic nutrition"]),
        ]),
        ("Respiration and transport", [
            ("Aerobic and anaerobic respiration", "Breaking down glucose with oxygen (aerobic) or without it (anaerobic) to release energy.", ["Respiration"]),
            ("Transportation in human beings", "Blood, the heart, blood vessels and lymph carry oxygen, food and waste around the body.", ["Circulatory system"]),
            ("Transportation in plants", "Xylem moves water and minerals by transpiration pull; phloem moves food by translocation.", ["Xylem and phloem"]),
        ]),
        ("Excretion", [
            ("Excretion in human beings", "Kidneys filter waste from blood in nephrons and make urine.", ["Transportation in human beings"]),
            ("Excretion in plants", "Plants remove waste through stomata, stored in leaves that fall, or as resins and gums.", ["Stomata"]),
        ]),
    ]),
    (6, "Control and Coordination", [
        ("Nervous system", [
            ("Neuron and nerve impulse", "Nerve cells carry messages as electrical impulses, passing across gaps called synapses.", ["Nervous tissue"]),
            ("Reflex action", "A quick automatic response to a stimulus, controlled by the spinal cord through a reflex arc.", ["Neuron and nerve impulse", "Stimulus and response"]),
            ("Human brain", "The main control centre, with fore-, mid- and hind-brain, protected by the skull and fluid.", ["Neuron and nerve impulse"]),
        ]),
        ("Coordination in plants", [
            ("Plant movements", "Plants respond to stimuli by quick movements, as in touch-me-not, or by growth towards light, gravity or water (tropisms).", ["Growth and movement in plants", "Stimulus and response"]),
            ("Plant hormones", "Chemicals such as auxins, gibberellins, cytokinins and abscisic acid that control plant growth.", ["Plant movements"]),
        ]),
        ("Hormones in animals", [
            ("Endocrine glands and hormones", "Glands that release hormones into the blood, such as insulin from the pancreas and thyroxine from the thyroid.", ["Hormones"]),
            ("Feedback mechanism", "The amount of hormone released is adjusted by the body's response, as with blood sugar and insulin.", ["Endocrine glands and hormones"]),
        ]),
    ]),
    (7, "How do Organisms Reproduce?", [
        ("Variation and asexual reproduction", [
            ("DNA copying and variation", "Reproduction copies DNA; small copying changes create variation that helps a species survive.", ["Meiosis and variation"]),
            ("Fission, fragmentation and regeneration", "Single-celled organisms split; some organisms break into pieces or regrow lost parts that form new individuals.", ["Asexual reproduction methods"]),
            ("Budding and spore formation", "A bud grows into a new organism, as in hydra; spores grow into new plants or fungi.", ["Asexual reproduction methods"]),
        ]),
        ("Sexual reproduction", [
            ("Sexual reproduction in flowering plants", "Pollination is followed by fertilisation, forming a seed and fruit.", ["Fertilisation and seed formation"]),
            ("Human reproduction", "Sperm from the testes fertilises the egg in the fallopian tube; the embryo grows in the uterus.", ["Human reproductive system", "Menstrual cycle, pregnancy and childbirth"]),
            ("Reproductive health", "Contraception, safe practices and awareness of sexually transmitted diseases protect health.", ["Human reproduction"]),
        ]),
    ]),
    (8, "Heredity", [
        ("Inheritance", [
            ("Inherited traits and variation", "Variations made during reproduction can be passed on and may help survival.", ["DNA copying and variation"]),
            ("Mendel's rules of inheritance", "Each trait is controlled by two copies of a gene; the dominant one shows and the recessive one is hidden, and traits are inherited separately.", ["Inherited traits and variation"]),
            ("Expression of traits", "Genes carry information for making proteins, which control traits.", ["Mendel's rules of inheritance"]),
            ("Sex determination", "In humans the father's chromosome decides the child's sex: X for a girl, Y for a boy.", ["Mendel's rules of inheritance"]),
        ]),
    ]),
    (9, "Light – Reflection and Refraction", [
        ("Reflection", [
            ("Image formation by spherical mirrors", "Images by concave and convex mirrors, found with ray diagrams, depend on where the object is.", ["Spherical mirrors", "Laws of reflection"]),
            ("Mirror formula and magnification", "1/v + 1/u = 1/f relates object and image distances to focal length; magnification is image height ÷ object height.", ["Image formation by spherical mirrors"]),
        ]),
        ("Refraction", [
            ("Refraction of light", "Light bends when it passes from one medium to another, as through a glass slab.", ["Light travels in a straight line"]),
            ("Refractive index", "How much a medium slows and bends light compared with air or vacuum.", ["Refraction of light"]),
            ("Image formation by lenses", "Convex and concave lenses form images by refraction, found with ray diagrams and the lens formula.", ["Refraction of light", "Convex and concave lenses"]),
            ("Power of a lens", "The inverse of focal length in metres, measured in dioptres.", ["Image formation by lenses"]),
        ]),
    ]),
    (10, "The Human Eye and the Colourful World", [
        ("The human eye", [
            ("Human eye", "The eye lens forms an image on the retina; the ciliary muscles change its focal length (accommodation).", ["Image formation by lenses"]),
            ("Defects of vision and their correction", "Myopia is corrected with a concave lens, hypermetropia with a convex lens; presbyopia comes with age.", ["Human eye", "Power of a lens"]),
        ]),
        ("Light in the world", [
            ("Refraction through a prism", "A prism bends light twice, changing its direction.", ["Refraction of light"]),
            ("Dispersion of white light", "Splitting of white light into its colours by a prism, as in a rainbow.", ["Refraction through a prism"]),
            ("Atmospheric refraction", "Bending of light in air layers, which makes stars twinkle and the Sun visible before sunrise.", ["Refraction of light"]),
            ("Scattering of light", "Small particles scatter light; it makes the sky blue and the Sun red at sunrise and sunset.", ["Tyndall effect", "Dispersion of white light"]),
        ]),
    ]),
    (11, "Electricity", [
        ("Current and potential", [
            ("Electric current", "A flow of electrons through a conductor, measured in amperes; conventional current flows opposite to the electrons.", ["Electric circuit", "Subatomic particles"]),
            ("Potential difference", "The work done to move a unit charge between two points, measured in volts; a cell maintains it.", ["Electric current", "Work"]),
        ]),
        ("Resistance", [
            ("Ohm's law", "The potential difference across a resistor is proportional to the current through it at a constant temperature.", ["Potential difference"]),
            ("Factors affecting resistance", "Resistance grows with length, falls with thickness, and depends on the material.", ["Ohm's law"]),
            ("Resistors in series and parallel", "In series resistances add; in parallel the reciprocals add.", ["Ohm's law"]),
        ]),
        ("Energy and power", [
            ("Heating effect and electric power", "Energy in a resistor is V × I × t; power is in watts and household energy in kilowatt hours.", ["Heating effect of electric current", "Ohm's law", "Power"]),
        ]),
    ]),
    (12, "Magnetic Effects of Electric Current", [
        ("Magnetic fields", [
            ("Magnetic field and field lines", "The region around a magnet where its force acts, shown by field lines from north to south.", ["Poles of a magnet"]),
            ("Field due to a current-carrying conductor", "Current makes circular field lines around a straight wire (right-hand thumb rule) and a bar-magnet-like field in a solenoid.", ["Magnetic field and field lines", "Magnetic effect of electric current"]),
            ("Force on a current-carrying conductor", "A conductor carrying current in a magnetic field feels a force, given by Fleming's left-hand rule.", ["Field due to a current-carrying conductor"]),
        ]),
        ("Electricity at home", [
            ("Domestic electric circuits", "Homes get 220 V AC at 50 Hz through live, neutral and earth wires, protected by fuses and earthing.", ["Electric current", "Heating effect and electric power"]),
        ]),
    ]),
    (13, "Our Environment", [
        ("Ecosystems", [
            ("Energy flow in ecosystems", "Producers make the Sun's energy available; energy is lost at each trophic level, which limits food chains.", ["Trophic levels"]),
            ("Biological magnification", "Harmful chemicals build up more at each higher level of a food chain.", ["Food chains and food webs"]),
        ]),
        ("Human impact", [
            ("Ozone layer depletion", "Chemicals such as CFCs thin the ozone layer that protects us from ultraviolet rays.", ["Earth's gravity, ozone and magnetic field"]),
            ("Biodegradable and non-biodegradable waste", "Waste that microbes can break down and waste they cannot; managing waste protects the environment.", ["Microbes as decomposers"]),
        ]),
    ]),
]
