from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters
import json, os, datetime

TOKEN = os.environ.get("TOKEN", "9269757529:AAEHeRrJjeLJy_xTB4BMN4Ru9-GAQG9NM28")
DATA_FILE = "data.json"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {"poids": [], "seances": []}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

PROFIL = {"taille": 187, "poids_depart": 104, "poids_cible": 80, "age": 45, "sexe": "H", "activite": 1.5}

def calc_macros(poids):
    mb = 10 * poids + 6.25 * PROFIL["taille"] - 5 * PROFIL["age"] + 5
    total = mb * PROFIL["activite"]
    cible = total - 600
    proteines = int(poids * 1.6)
    lipides = int(poids * 0.8)
    glucides = int((cible - proteines * 4 - lipides * 9) / 4)
    return int(cible), proteines, lipides, glucides

PROG_PHASE1_A = [
    ("Squat au poids du corps", "3", "15", "PDC", "Descente controlee 2s, cuisses paralleles minimum.", "Jambes"),
    ("Developpe couche barre", "3", "8", "40-50 kg", "Barre au niveau poitrine, descente 2s.", "Pectoraux, triceps"),
    ("Rowing barre buste penche", "3", "10", "30-40 kg", "Buste a 45 degres, tire vers le nombril.", "Dos, biceps"),
    ("Pompes (genoux/inclinees)", "3", "8-12", "PDC", "Coudes a 45 degres, corps gaine.", "Pectoraux"),
    ("Gainage planche", "3", "30s", "PDC", "Corps aligne, abdos contractes.", "Core"),
]
PROG_PHASE1_B = [
    ("Souleve de terre roumain", "3", "8", "40 kg", "Dos plat, barre proche des tibias, descente controlee.", "Chaine posterieure"),
    ("Developpe militaire barre", "3", "8", "20-25 kg", "Debout, gaine, barre devant le visage.", "Epaules"),
    ("Tractions assistees (negatives 5s)", "3", "5", "PDC/elastique", "Saute en haut, descends le plus lentement possible.", "Dos"),
    ("Dips (pieds au sol)", "3", "6-8", "PDC", "Buste legerement penche, descente a 90 degres.", "Triceps, pectoraux"),
    ("Fentes marchees", "3", "10/jambe", "PDC", "Grand pas, genou arriere vers le sol.", "Jambes"),
    ("Gainage lateral", "3", "20s/cote", "PDC", "Corps aligne, hanche haute.", "Core"),
]

PLANNING = {
    "lundi": "Muscu Full Body A (maison) - 45 min",
    "mardi": "Course 30 min zone 2 (avec ou sans chienne)",
    "mercredi": "Muscu Full Body B (maison) - 45 min",
    "jeudi": "Course facile 25 min OU grande balade 45 min avec la chienne",
    "vendredi": "Muscu Full Body A (maison) - 45 min",
    "samedi": "Course longue 45-60 min (avec la chienne si OK)",
    "dimanche": "Grande balade 45-60 min (foret/parc) - repos muscu",
}

def menu_principal():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Planning semaine", callback_data="planning")],
        [InlineKeyboardButton("Seance A (Full Body)", callback_data="seance_A")],
        [InlineKeyboardButton("Seance B (Full Body)", callback_data="seance_B")],
        [InlineKeyboardButton("Gamelle-type (3 P)", callback_data="gamelle")],
        [InlineKeyboardButton("Suivi de poids", callback_data="poids")],
        [InlineKeyboardButton("Mes macros", callback_data="macros")],
        [InlineKeyboardButton("Conseils", callback_data="conseils")],
    ])

def menu_retour():
    return InlineKeyboardMarkup([[InlineKeyboardButton("Retour", callback_data="menu")]])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    poids_actuel = data["poids"][-1]["valeur"] if data["poids"] else PROFIL["poids_depart"]
    msg = (
        "CALISTHENIE MILITAIRE\n"
        "Profil : 1m87 - 45 ans - objectif 80 kg\n\n"
        f"Poids actuel : {poids_actuel} kg\n"
        f"Objectif : {PROFIL['poids_cible']} kg\n"
        f"A perdre : {poids_actuel - PROFIL['poids_cible']} kg\n\n"
        "Choisis une option :"
    )
    await update.message.reply_text(msg, reply_markup=menu_principal())

async def start_from_callback(query, context):
    data = load_data()
    poids = data["poids"][-1]["valeur"] if data["poids"] else PROFIL["poids_depart"]
    msg = (
        "CALISTHENIE MILITAIRE\n\n"
        f"Poids actuel : {poids} kg\n"
        f"Objectif : {PROFIL['poids_cible']} kg\n\n"
        "Choisis une option :"
    )
    await query.edit_message_text(msg, reply_markup=menu_principal())

async def afficher(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    try:
        await query.answer()
    except Exception:
        pass
    d = query.data

    if d == "menu":
        return await start_from_callback(query, context)

    if d == "planning":
        txt = "PLANNING SEMAINE\n\n"
        for jour, contenu in PLANNING.items():
            txt += f"{jour.capitalize()} : {contenu}\n"
        txt += "\nBalade chienne obligatoire tous les jours (25 min marche, matin)."
        return await query.edit_message_text(txt, reply_markup=menu_retour())

    if d in ("seance_A", "seance_B"):
        prog = PROG_PHASE1_A if d == "seance_A" else PROG_PHASE1_B
        titre = "SEANCE A - FULL BODY\n\n" if d == "seance_A" else "SEANCE B - FULL BODY\n\n"
        txt = titre
        for i, (nom, series, reps, charge, desc, muscles) in enumerate(prog, 1):
            txt += f"{i}. {nom}\n"
            txt += f"   {series} x {reps}   |   {charge}\n"
            txt += f"   {desc}\n"
            txt += f"   Muscles : {muscles}\n\n"
        txt += "Repos entre series : 60-90s\n"
        txt += "Echauffement 10 min avant (velo/marche + mobilite)"
        return await query.edit_message_text(txt, reply_markup=menu_retour())

    if d == "gamelle":
        txt = (
            "GAMELLE-TYPE - REGLE DES 3 P\n\n"
            "Structure de l'assiette :\n"
            "- 1/2 assiette = LEGUMES (volume, satiete)\n"
            "- 1/4 = PROTEINES (40-50 g)\n"
            "- 1/4 = FECULENTS (1 poing ferme cuit)\n\n"
            "Exemples concrets (~650 kcal, ~50 g proteines) :\n\n"
            "Poulet-riz : 200g poulet + 150g riz complet + brocoli a volonte + 1 c.a.s huile olive\n\n"
            "Boeuf-patate : 180g boeuf 5% + 200g patate douce + haricots verts + moutarde\n\n"
            "Thon-pates : 2 boites thon + 150g pates completes + tomates + basilic\n\n"
            "Oeufs-quinoa : 4 oeufs + 150g quinoa + epinards + 200g skyr\n\n"
            "A eviter : boudin (tres gras), confiture (sucre pur), pain blanc, sauces industrielles\n"
            "A privilegier : poulet, boeuf 5%, thon, oeufs, skyr, legumes en volume"
        )
        return await query.edit_message_text(txt, reply_markup=menu_retour())

    if d == "poids":
        data = load_data()
        txt = "SUIVI DE POIDS\n\n"
        if data["poids"]:
            txt += "Historique :\n"
            for p in data["poids"][-10:]:
                txt += f"- {p['date']} : {p['valeur']} kg\n"
            if len(data["poids"]) >= 2:
                diff = data["poids"][-1]["valeur"] - data["poids"][-2]["valeur"]
                txt += f"\nDerniere variation : {diff:+.1f} kg\n"
        else:
            txt += "Aucune pesee enregistree.\n"
        txt += "\nEnvoie ton poids en kg (ex: 103.5) pour l'enregistrer."
        return await query.edit_message_text(txt, reply_markup=menu_retour())

    if d == "macros":
        data = load_data()
        poids = data["poids"][-1]["valeur"] if data["poids"] else PROFIL["poids_depart"]
        kcal, prot, lip, gluc = calc_macros(poids)
        txt = (
            f"TES MACROS (pour {poids} kg)\n\n"
            f"Calories cibles : {kcal} kcal/jour\n"
            f"Proteines : {prot} g (1,6 g/kg)\n"
            f"Lipides : {lip} g\n"
            f"Glucides : {gluc} g\n\n"
            "Repartition sur ta journee (jeune intermittent) :\n"
            f"- Cafe matin : 5 kcal\n"
            f"- Gamelle midi : ~{kcal // 3} kcal, ~{prot // 3} g proteines\n"
            f"- Collation 16-17h : ~{kcal // 6} kcal, ~30 g proteines\n"
            f"- Diner : ~{kcal // 3} kcal, ~{prot // 3} g proteines\n\n"
            "La collation 16-17h est NON NEGOCIABLE - c'est elle qui protege ton muscle."
        )
        return await query.edit_message_text(txt, reply_markup=menu_retour())

    if d == "conseils":
        txt = (
            "CONSEILS CLES\n\n"
            "Entrainement :\n"
            "- Echauffement 10 min obligatoire\n"
            "- Recuperation : 48h entre memes muscles\n"
            "- Progression : +1 rep OU +2,5 kg/semaine\n"
            "- Aucune seance a l'echec en phase 1\n\n"
            "Alimentation (jeune intermittent) :\n"
            "- Cafe matin noir, sans sucre\n"
            "- Gamelle midi = regle des 3 P\n"
            "- Collation 16-17h obligatoire\n"
            "- Diner riche en proteines, leger en feculents\n"
            "- Pas de grignotage apres 20h (the + brossage de dents)\n\n"
            "Chienne :\n"
            "- Balade 25 min tous les jours (marche)\n"
            "- Course avec elle seulement si elle ne tire pas\n"
            "- Eau + ombre si > 22 degres\n\n"
            "Pieges du gros mangeur :\n"
            "- Se lacher le soir -> gamelle midi ENORME en volume\n"
            "- Confondre soif et faim -> 2,5-3 L d'eau/jour\n"
            "- Calories cachees (sauces, huiles) -> mesurer"
        )
        return await query.edit_message_text(txt, reply_markup=menu_retour())

async def enregistrer_poids(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        poids = float(update.message.text.replace(",", "."))
        if not (50 <= poids <= 200):
            raise ValueError
        data = load_data()
        date = datetime.date.today().isoformat()
        data["poids"].append({"date": date, "valeur": poids})
        save_data(data)
        diff = ""
        if len(data["poids"]) >= 2:
            d = poids - data["poids"][-2]["valeur"]
            diff = f"\nVariation : {d:+.1f} kg"
        await update.message.reply_text(
            f"Poids enregistre : {poids} kg ({date}){diff}",
            reply_markup=menu_principal()
        )
    except ValueError:
        await update.message.reply_text(
            "Envoie un nombre valide (ex: 103.5) ou utilise /start pour le menu."
        )

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(afficher))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, enregistrer_poids))
    print("Bot lance. Va sur Telegram et envoie /start a ton bot.")
    app.run_polling()

if __name__ == "__main__":
    main()
