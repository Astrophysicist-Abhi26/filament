"""
The astronomy taxonomy: 8 fields, 34 sub-fields, each with keyword patterns.

A sub-field id is "<field>.<name>" (clusters.icm). Patterns are case-insensitive regular expressions.
  "!..."  strong: one mention in the description is enough to tag the sub-field
  "~..."  generic: never tags on its own, even in a title; it only counts towards the two-pattern rule
  "@..."  read in the title only, and strong there
Otherwise a sub-field is tagged when the title matches, or when two different patterns match the text.

A posting belongs on the site only if it has a topic outside CONTEXT_ONLY: machine learning, statistics,
software and instrumentation need astronomy beside them, unless the source itself is an AI source.
The field filter and every ranking profile use these ids; tests/test_config.py fails on an unknown one.
"""

import re

FIELDS = {
    "clusters": "Galaxy clusters & hot gas",
    "xray": "X-ray & high-energy astrophysics",
    "galaxies": "Galaxies",
    "cosmo": "Cosmology & large-scale structure",
    "radio": "Radio astronomy & 21 cm",
    "stars": "Stars, planets & gravitational waves",
    "ml": "AI, statistics & software",
    "inst": "Instruments & missions",
    "astro": "Astronomy (general)",
}

SUBFIELDS = {
    # ── her own field ──────────────────────────────────────────────────────
    "clusters.icm": ("Clusters & the intracluster medium", [
        r"!\bgalaxy clusters?\b", r"!\bclusters? of galaxies\b", r"!\bintra-?cluster (medium|gas|plasma)\b", r"!\bICM\b",
        r"!\bcluster (outskirts|cores?|atmospheres?|astrophysics)\b", r"\bhot (gas|plasma|haloe?s?|atmospheres?)\b",
        r"\b(Perseus|Coma|Virgo|Centaurus) cluster\b", r"\bAbell \d+"]),
    "clusters.mergers": ("Mergers, shocks & cold fronts", [
        r"!\b(merging|colliding) (galaxy )?clusters?\b", r"!\bcluster mergers?\b", r"!\bcold fronts?\b", r"!\bbullet cluster\b",
        r"\b(merger|bow) shocks?\b", r"\bsloshing\b", r"~\bturbulen\w+", r"~\bshocks?\b"]),
    "clusters.cooling": ("Cool cores & AGN feedback", [
        r"!\bcool(ing)?[- ](cores?|flows?)\b", r"!\bAGN feedback\b", r"!\bX-ray cavit\w+", r"!\bradio[- ]mode feedback\b",
        r"~\bfeedback\b", r"\bbrightest cluster galax\w+|\bBCGs?\b", r"\b(jet|black hole) feedback\b"]),
    "clusters.radio": ("Radio halos, relics & diffuse emission", [
        r"!\bradio (halos?|haloes|relics?|mini-?halos?)\b", r"!\bdiffuse radio\b", r"!\bnon-?thermal emission\b",
        r"\bcluster magnetic fields?\b", r"\bsynchrotron\b", r"~\bcosmic[- ]rays?\b"]),
    "clusters.sz": ("Sunyaev–Zel'dovich effect", [
        r"!\bSunyaev\b", r"!\b(thermal|kinetic|kinematic) SZ\b", r"!\bt?SZ effect\b", r"\bSZ\b"]),
    "clusters.surveys": ("Cluster surveys, masses & cosmology", [
        r"!\bcluster (cosmology|counts|abundance|mass(es)?|surveys?|mass function)\b", r"!\bmass calibration\b",
        r"!\bhydrostatic mass(es)?\b", r"\bscaling relations?\b", r"\bhalo mass function\b"]),
    "clusters.groups": ("Groups, filaments & the warm–hot gas", [
        r"!\bgalaxy groups?\b", r"!\bgroups? of galaxies\b", r"!\bWHIM\b", r"!\bwarm[- –]hot\b", r"!\bcosmic web\b",
        r"!\bcircum-?galactic\b|\bCGM\b", r"!\bintra-?group\b", r"\bfilaments?\b", r"\bmissing baryons?\b"]),
    # ── X-ray and high energy ──────────────────────────────────────────────
    "xray.data": ("X-ray missions, imaging & spectroscopy", [
        r"!\bX-?rays?\b", r"!\bXMM(-Newton)?\b", r"!\bChandra\b(?! ?(sekhar|shekhar))", r"!\bXRISM\b", r"!\beROSITA\b", r"!\bNuSTAR\b",
        r"!\bAstroSat\b", r"!\bXSPEC\b", r"!\bNewAthena\b|\bAthena\b", r"!\bEinstein Probe\b", r"!\bXPoSat\b|\bIXPE\b",
        r"\bNICER\b|\bSwift\b", r"\bmicrocalorimet\w+", r"\bX-ray spectr\w+"]),
    "xray.agn": ("AGN & supermassive black holes", [
        r"!\bAGNs?\b", r"!\bactive galactic nucle\w+", r"!\b(super-?massive|massive) black holes?\b", r"!\bquasars?\b", r"!\bblazars?\b",
        r"\bjets?\b", r"~\baccretion\b", r"\btidal disruption\b"]),
    "xray.compact": ("Compact objects & X-ray binaries", [
        r"!\bX-ray binar\w+", r"!\bneutron stars?\b", r"!\bpulsars?\b", r"!\bcompact objects?\b", r"!\bmagnetars?\b", r"~\baccretion\b",
        r"\bstellar[- ]mass black holes?\b", r"!\bultra-?luminous X-ray\b"]),
    "xray.gc": ("Galactic Centre, supernova remnants & hot ISM", [
        r"!\bGalactic Cent(re|er)\b", r"!\bSgr A\b|\bSagittarius A\b", r"!\bsupernova remnants?\b|\bSNRs?\b", r"!\bhot ISM\b",
        r"!\bdiffuse X-ray\b", r"!\beROSITA bubbles?\b|\bFermi bubbles?\b", r"\bX-ray background\b"]),
    "xray.transients": ("High-energy transients", [
        r"!\bgamma[- ]ray bursts?\b|\bGRBs?\b", r"!\btidal disruption events?\b|\bTDEs?\b", r"!\bfast X-ray transients?\b",
        r"!\btime[- ]domain\b", r"!\bmulti-?messenger\b", r"\btransients?\b", r"!\bfast radio bursts?\b|\bFRBs?\b"]),
    "xray.gamma": ("Gamma rays, cosmic rays & astroparticle", [
        r"!\bhigh[- ]energy astrophysics\b", r"!\bgamma[- ]ray (astronomy|astrophysics|telescope\w*|source\w*)\b", r"!\bCTAO?\b|\bCherenkov Telescope\b",
        r"!\bastroparticle\b", r"!\bcosmic rays?\b", r"\bFermi[- ]LAT\b|\bH\.E\.S\.S\.", r"\bneutrino astronomy\b", r"\bparticle acceleration\b"]),
    # ── galaxies ───────────────────────────────────────────────────────────
    "galaxies.dynamics": ("Galaxy dynamics & structure", [
        r"!\bgala(xy|ctic) dynamics\b", r"!\bstellar dynamics\b", r"!\brotation curves?\b", r"!\bgalaxy (structure|kinematics)\b",
        r"!\bgalactic archaeolog\w+", r"!\bMilky Way\b", r"\bkinematics?\b", r"\bdark matter hal(o|oe)s?\b", r"\bbars? and spirals?\b",
        r"!\bintra-?cluster light\b", r"!\bdwarf galax\w+"]),
    "galaxies.env": ("Galaxies in clusters & environment", [
        r"!\benvironmental quenching\b", r"!\bram[- ]pressure\b", r"!\bjellyfish galax\w+", r"!\bgalax\w+ in clusters\b",
        r"!\bgalaxy environments?\b", r"\bquenching\b", r"\benvironments?\b.{0,40}\bgalax"]),
    "galaxies.evolution": ("Galaxy formation & evolution", [
        r"!\bgalaxy (formation|evolution)\b", r"!\bgalaxy formation and evolution\b", r"!\bextra-?galactic\b", r"!\bnearby galax\w+",
        r"!\bstar[- ]formation histor\w+", r"\bstarbursts?\b", r"\bgalax(y|ies)\b", r"\bstellar populations?\b", r"\bJWST\b", r"\bblack hole growth\b"]),
    "galaxies.highz": ("High-redshift universe & reionization", [
        r"!\bhigh[- ]redshift\b|\bhigh-z\b", r"!\breionization\b|\breionisation\b", r"!\bcosmic (dawn|noon)\b", r"!\bfirst (stars|galaxies)\b",
        r"!\bearly (galaxies|universe)\b"]),
    "galaxies.ism": ("Interstellar medium & star formation", [
        r"!\binterstellar\b", r"!\bmultiphase\b", r"!\bmolecular clouds?\b", r"!\bISM\b", r"\bstar formation\b", r"\bdust\b", r"\bALMA\b"]),
    # ── cosmology ──────────────────────────────────────────────────────────
    "cosmo.lss": ("Large-scale structure & galaxy surveys", [
        r"!\blarge[- ]scale structure\b", r"!\bgalaxy (surveys?|clustering)\b", r"!\bweak lensing\b", r"!\bEuclid\b", r"!\bDESI\b", r"!\bLSST\b|\bRubin\b",
        r"!\bredshift surveys?\b", r"!\bRoman Space Telescope\b", r"~\bRoman\b", r"\bBAO\b", r"!\b4MOST\b", r"!\bSPHEREx\b"]),
    "cosmo.lensing": ("Gravitational lensing", [r"!\b(strong|weak|gravitational) (gravitational )?lens(ing|es)\b", r"\blensing\b"]),
    "cosmo.dm": ("Dark matter & dark energy", [r"!\bdark (matter|energy|sector|universe)\b", r"\bmodified gravity\b", r"\bHubble (constant|tension)\b"]),
    "cosmo.cmb": ("CMB & millimetre cosmology", [r"!\bcosmic microwave background\b", r"!\bCMB\b", r"!\bSimons Observatory\b", r"\bmillimet(re|er)\b", r"\bmm[- ]Universe\b"]),
    "cosmo.general": ("Cosmology (general)", [r"!\bcosmolog\w+", r"\binflation\b", r"\bN-body\b|\bhydrodynamic\w* simulations?\b"]),
    # ── radio ──────────────────────────────────────────────────────────────
    "radio.obs": ("Radio & interferometry", [
        r"!\bradio (astronom\w+|telescopes?|interferomet\w+|galax\w+|surveys?|observ\w+|astrophysic\w+)\b", r"!\bu?GMRT\b", r"!\bLOFAR\b", r"!\bMeerKAT\b",
        r"!\bSKAO?\b|\bSquare Kilomet\w+", r"!\bVLA\b|\bASKAP\b|\bVLBI\b|\bNRAO\b|\bASTRON\b", r"!\bEvent Horizon Telescope\b|\bngEHT\b"]),
    "radio.eor": ("21 cm & epoch of reionization", [r"!\b21[- ]?cm\b", r"!\bepoch of reioni[sz]ation\b|\bEoR\b", r"!\bline[- ]intensity mapping\b", r"\bHI\b"]),
    # ── further away ───────────────────────────────────────────────────────
    "stars.stellar": ("Stars & stellar populations", [
        r"!\bstellar (physics|evolution|astrophysics|structure|feedback)\b", r"!\bastero-?seismolog\w+", r"!\bwhite dwarfs?\b", r"!\bsupernova\w*\b(?! remnant)",
        r"!\bbinary stars?\b", r"!\bGaia\b", r"\bstars?\b", r"!\bCepheids?\b", r"\bvariable stars?\b"]),
    "stars.planets": ("Exoplanets & planetary science", [r"!\bexo-?planet\w*", r"!\bplanet(ary)? (formation|science|atmospheres?)\b", r"!\bbrown dwarfs?\b", r"\bplanets?\b", r"!\bastrobiolog\w+"]),
    "stars.solar": ("Sun & heliosphere", [r"!\bsolar (physics|flares?|corona|wind|astronomy)\b", r"!\bheliophysic\w+", r"!\bAditya[- ]L1\b", r"\bspace weather\b"]),
    "stars.gw": ("Gravitational waves & relativity", [r"!\bgravitational[- ]waves?\b", r"!\bLIGO\b|\bLISA\b|\bVirgo collaboration\b", r"!\bpulsar timing\b", r"\bgeneral relativity\b", r"!\bnumerical relativity\b"]),
    # ── methods ────────────────────────────────────────────────────────────
    "ml.astro": ("Machine learning for astronomy & science", [
        r"!\b(AI|machine learning|deep learning) (for|in|and) (astro\w+|cosmolog\w+|physics|science|scientific|fundamental)\b",
        r"!\b(astro\w+|cosmolog\w+|physics|science) (and|with|&) (AI|machine learning|artificial intelligence|deep learning)\b", r"!\bastro-?(informatics|ML|AI|statistics)\b",
        r"!\bAI[- ]for[- ]science\b|\bAI4Science\b", r"!\bsimulation[- ]based inference\b", r"!\bphysics[- ]informed\b", r"!\bscientific machine learning\b",
        r"!\bdata[- ]intensive (astronomy|science)\b"]),
    "ml.general": ("AI & machine learning", [
        r"!\bmachine learning\b", r"!\bdeep learning\b", r"!\bartificial intelligence\b", r"!\bneural networks?\b", r"\bAI\b", r"\bfoundation models?\b",
        r"\blarge language models?\b|\bLLMs?\b", r"\bgenerative (AI|models?)\b", r"\breinforcement learning\b", r"\bcomputer vision\b", r"\b(NeurIPS|ICML|ICLR|MLSS)\b"]),
    "ml.stats": ("Statistics & inference", [r"!\bBayesian\b", r"!\bstatistical (methods|inference|learning)\b", r"\bMCMC\b", r"\bdata science\b", r"\binverse problems?\b"]),
    "ml.software": ("Software, pipelines & HPC", [r"!\bhigh[- ]performance computing\b|\bHPC\b", r"!\bresearch software\b", r"~\bpipelines?\b", r"~\bPython\b", r"\bscientific (software|computing)\b", r"~\bdata analysis\b"]),
    "inst.missions": ("Instruments, detectors & missions", [r"!\binstrumentation\b", r"\bdetectors?\b", r"!\bspace (missions?|telescopes?|instruments?)\b", r"\bcalibration\b", r"\bspectrographs?\b", r"\badaptive optics\b", r"\btelescopes?\b"]),
    "astro.general": ("Astronomy (general)", [
        r"!\bastronom\w+", r"!\bastrophysic\w+", r"\bobservator(y|ies)\b", r"!\bspace sciences?\b", r"\bIUCAA\b|\bESO\b|\bESA\b|\bSTScI\b|\bARIES\b"]),
}


def field_of(node):
    return node.split(".", 1)[0]


CONTEXT_ONLY = {"ml.general", "ml.stats", "ml.software", "inst.missions"}
AI_TOPICS = {"ml.astro", "ml.general", "ml.stats"}


def _compile(pattern):
    title_only = pattern.startswith("@")
    return (pattern.startswith("!") or title_only, pattern.startswith("~"), title_only,
            re.compile(pattern.lstrip("!~@"), re.I))


# Patterns made only of acronyms and proper names are matched case-sensitively, so "ism", "hi", "swift"
# or "roman" in ordinary prose do not count.
_NAMES = {"Roman", "Virgo", "Athena", "Swift", "Gaia", "Euclid", "Rubin", "Fermi", "LAT", "EoR", "TeV", "collaboration", "Space",
          "Telescope", "Perseus", "Coma", "Centaurus", "cluster", "Sgr", "Chandra", "sekhar", "shekhar", "s", "o", "O"}


def _cased(p):
    words = re.findall(r"[A-Za-z]+", re.sub(r"\\[a-zA-Z]", " ", p))
    return bool(words) and all(w in _NAMES or w.rstrip("s").isupper() for w in words)


def _build(p):
    strong, generic, title_only, rx = _compile(p)
    return strong, generic, title_only, re.compile(rx.pattern) if _cased(p) else rx


COMPILED = {sid: [_build(p) for p in pats] for sid, (_, pats) in SUBFIELDS.items()}
NODES = set(FIELDS) | set(SUBFIELDS)


def label(node):
    return SUBFIELDS[node][0] if node in SUBFIELDS else FIELDS.get(node, node)


def tag(title, text):
    """Sub-fields found in a posting, strongest first, as [(id, strength)]."""
    title, text = title or "", text or ""
    out = []
    for sid, pats in COMPILED.items():
        t_hits = d_hits = specific = 0
        strong_hit = False
        for strong, generic, title_only, rx in pats:
            if rx.search(title):
                if generic:
                    d_hits += 1
                else:
                    t_hits += 1
            elif not title_only and rx.search(text):
                d_hits += 1
                specific += not generic
                strong_hit = strong_hit or strong
        if t_hits or strong_hit or (d_hits >= 2 and specific):
            out.append((sid, 3 * t_hits + d_hits))
    out.sort(key=lambda x: -x[1])
    return out
