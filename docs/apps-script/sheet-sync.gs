/**
 * ================================================================
 *  SYNCHRONISATION DU TABLEUR VERS LE SITE (issue #87)
 * ================================================================
 *  Ce fichier n'est PAS lancé par le site : il se colle dans le projet
 *  Apps Script du tableur, à côté de votre script existant.
 *
 *  CE QU'IL FAIT :
 *   - pousse les lignes de l'onglet "<date> (data)" vers le site, après
 *     chaque réponse au formulaire, chaque modification de l'organisateur
 *     et chaque promotion de la liste d'attente ;
 *   - rattrape toutes les 5 minutes les envois échoués ;
 *   - n'envoie jamais une date déjà passée.
 *
 *  MISE EN PLACE (une fois) :
 *   1) Project Settings (roue dentée) > Script Properties, ajouter :
 *        KARAOKE_SYNC_URL    = https://<votre-site>/api/admin/guests/import/
 *        KARAOKE_SYNC_TOKEN  = la même valeur que KARAOKE_SYNC_TOKEN côté site
 *   2) Dans votre script existant, faire les 3 modifications décrites en bas
 *      de ce fichier (ajout d'un appel, et renommer onEdit).
 *   3) Lancer installerSynchronisation() une fois et accepter les
 *      autorisations. Elle crée le déclencheur de modification et le
 *      déclencheur de rattrapage de 5 minutes.
 *
 *  RÈGLE DE NOMMAGE : un déclencheur ne peut pas viser une fonction dont le
 *  nom finit par "_". Le rattrapage s'appelle donc synchroniserEnAttente.
 *
 *  JOURNAUX : on n'écrit jamais le contenu des lignes (noms, remarques)
 *  dans les journaux : ils sont visibles de tous les éditeurs du script.
 * ================================================================
 */

const PROP_SYNC_URL = "KARAOKE_SYNC_URL";
const PROP_SYNC_TOKEN = "KARAOKE_SYNC_TOKEN";
const PROP_SYNC_EN_ATTENTE = "KARAOKE_SYNC_EN_ATTENTE"; // liste JSON des onglets pas encore envoyés
const PROP_SYNC_REMPLACER = "KARAOKE_SYNC_REMPLACER";   // onglets à envoyer avec replace (après une remise à zéro)

// ----------------------------------------------------------------
//  Envoi
// ----------------------------------------------------------------

/**
 * Appelée à chaque changement d'un onglet de session. Ajoute l'onglet à
 * la liste d'attente, puis tente l'envoi tout de suite.
 */
function synchroniserVersSite_(nomOnglet) {
  const props = PropertiesService.getScriptProperties();
  const enAttente = lireEnAttente_(props);
  if (enAttente.indexOf(nomOnglet) === -1) enAttente.push(nomOnglet);
  props.setProperty(PROP_SYNC_EN_ATTENTE, JSON.stringify(enAttente));
  envoyerDate_(nomOnglet);
}

/**
 * Appelée après une remise à zéro de l'onglet (creerFormulaireKaraoke) : le site
 * retire alors les invités de cette soirée qui ne sont plus dans l'onglet (#89).
 * Reste en attente avec ce marquage tant que l'envoi n'a pas réussi.
 */
function synchroniserRemplacement_(nomOnglet) {
  const props = PropertiesService.getScriptProperties();
  const remplacer = lireListe_(props, PROP_SYNC_REMPLACER);
  if (remplacer.indexOf(nomOnglet) === -1) remplacer.push(nomOnglet);
  props.setProperty(PROP_SYNC_REMPLACER, JSON.stringify(remplacer));
  synchroniserVersSite_(nomOnglet);
}

/**
 * Déclencheur toutes les 5 minutes : renvoie ce qui n'a pas pu partir.
 * Le nom ne finit pas par "_" : un déclencheur ne peut pas viser une
 * fonction privée.
 */
function synchroniserEnAttente() {
  lireEnAttente_(PropertiesService.getScriptProperties()).forEach(envoyerDate_);
}

/**
 * Envoie un onglet de session. Le site reçoit la liste COMPLÈTE de
 * l'onglet : un renvoi est donc sans risque (import idempotent).
 */
function envoyerDate_(nomOnglet) {
  const props = PropertiesService.getScriptProperties();
  const iso = dateIsoDepuisNom_(nomOnglet);

  // Date illisible : on le signale (sans cela, rien ne part et personne ne le voit).
  if (!iso) {
    console.error("⚠️ Date non reconnue, rien envoyé (attendu AAAA-MM-JJ ou JJ/MM/AAAA) : " + nomOnglet);
    retirerEnAttente_(props, nomOnglet);
    return;
  }
  // Date déjà passée : on ne l'envoie jamais, on la retire de l'attente.
  if (iso < aujourdhuiIso_()) {
    retirerEnAttente_(props, nomOnglet);
    return;
  }

  const remplacer = lireListe_(props, PROP_SYNC_REMPLACER).indexOf(nomOnglet) !== -1;

  const url = props.getProperty(PROP_SYNC_URL);
  const token = props.getProperty(PROP_SYNC_TOKEN);
  if (!url || !token) {
    console.error("⚠️ KARAOKE_SYNC_URL ou KARAOKE_SYNC_TOKEN manquant dans les Script Properties.");
    return;
  }

  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const nomData = (nomOnglet.substring(0, 100 - SUFFIXE_DATA.length) + SUFFIXE_DATA).substring(0, 100);
  const dataSheet = ss.getSheetByName(nomData);
  if (!dataSheet) {
    retirerEnAttente_(props, nomOnglet);
    return;
  }

  const lignes = dataSheet.getLastRow() > 1
    ? dataSheet.getRange(2, 1, dataSheet.getLastRow() - 1, NB_COLS_DATA).getValues()
    : [];
  const corps = {
    event_date: iso,
    replace: remplacer,
    rows: lignes.map(r => ({
      pseudo: String(r[DATA_COL.PSEUDO] ?? ""),
      fullname: String(r[DATA_COL.NOM] ?? ""),
      status: String(r[DATA_COL.STATUT] ?? ""),
      invites: String(r[DATA_COL.INVITES] ?? ""),
      response_id: String(r[DATA_COL.ID] ?? "")
    }))
  };

  try {
    const reponse = UrlFetchApp.fetch(url, {
      method: "post",
      contentType: "application/json",
      headers: { "X-Sync-Token": token },
      payload: JSON.stringify(corps),
      muteHttpExceptions: true
    });
    const code = reponse.getResponseCode();
    if (code === 200) {
      retirerEnAttente_(props, nomOnglet);
      console.log("✅ Synchronisé : " + nomOnglet + " (" + corps.rows.length + " ligne(s))");
    } else {
      // Reste en attente : le déclencheur de 5 minutes réessaiera.
      console.error("⚠️ Synchronisation refusée (code " + code + ") : " + nomOnglet);
    }
  } catch (err) {
    console.error("⚠️ Synchronisation impossible (" + nomOnglet + ") : " + err.message);
  }
}

// ----------------------------------------------------------------
//  Déclencheurs : à créer une seule fois
// ----------------------------------------------------------------

/**
 * À lancer une fois. Crée le déclencheur de modification (installable,
 * obligatoire pour appeler une adresse externe) et le rattrapage.
 * Ne touche pas au déclencheur de soumission du formulaire.
 */
function installerSynchronisation() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  ScriptApp.getProjectTriggers()
    .filter(t => ["synchroniserEnAttente", "onEditAdmin"].indexOf(t.getHandlerFunction()) !== -1)
    .forEach(t => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger("onEditAdmin").forSpreadsheet(ss).onEdit().create();
  ScriptApp.newTrigger("synchroniserEnAttente").timeBased().everyMinutes(5).create();
  console.log("✅ Synchronisation installée : modifications + rattrapage toutes les 5 minutes.");
}

// ----------------------------------------------------------------
//  Outils
// ----------------------------------------------------------------

/** "2027-01-15" ou "15/01/2027" → "2027-01-15". Autre format → null. */
function dateIsoDepuisNom_(nomOnglet) {
  if (/^\d{4}-\d{2}-\d{2}$/.test(nomOnglet)) return nomOnglet;
  const fr = nomOnglet.match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
  return fr ? fr[3] + "-" + fr[2] + "-" + fr[1] : null;
}

function aujourdhuiIso_() {
  return Utilities.formatDate(new Date(), Session.getScriptTimeZone(), "yyyy-MM-dd");
}

function lireEnAttente_(props) {
  return lireListe_(props, PROP_SYNC_EN_ATTENTE);
}

function lireListe_(props, cle) {
  return JSON.parse(props.getProperty(cle) || "[]");
}

/** Retire un onglet de la liste d'attente et de la liste des remplacements. */
function retirerEnAttente_(props, nomOnglet) {
  const restants = lireEnAttente_(props).filter(nom => nom !== nomOnglet);
  props.setProperty(PROP_SYNC_EN_ATTENTE, JSON.stringify(restants));
  const remplacer = lireListe_(props, PROP_SYNC_REMPLACER).filter(nom => nom !== nomOnglet);
  props.setProperty(PROP_SYNC_REMPLACER, JSON.stringify(remplacer));
}

// ================================================================
//  LES 3 MODIFICATIONS À FAIRE DANS VOTRE SCRIPT EXISTANT
// ================================================================
//  1) onEdit devient onEditAdmin (le nom onEdit doit disparaître, sinon
//     le déclencheur simple et l'installable s'exécutent tous les deux) :
//        function onEditAdmin(e) { ... }
//     Et à la fin de la fonction, après reconstruireVueEnsemble_(...) :
//        synchroniserVersSite_(nomOnglet);
//
//  2) trierReponsesParDate : dans la boucle allDates.forEach, après
//     redessinerOngletSession_(...), seulement si la réponse a touché cet
//     onglet (écriture, ou passage à "Annulé") :
//        if (aChoisiCetteDate || rowIndex0 !== -1) synchroniserVersSite_(dateTabName);
//
//  3) creerFormulaireKaraoke : dans la boucle allDates.forEach, après
//     redessinerOngletSession_(...) (l'onglet vient d'être vidé) :
//        synchroniserRemplacement_(dateName);
//     Le site retire alors les invités de cette soirée. Une soirée passée n'est pas envoyée.
//
//  3) revaliderEtRecalculerManuellement : après redessinerOngletSession_,
//     si des personnes ont été promues :
//        if (nouvellesPromotions.length > 0) synchroniserVersSite_(dateName);
// ================================================================
