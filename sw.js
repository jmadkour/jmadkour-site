/* Service worker de jmadkour.org
 *
 * Rend le site installable comme une application (Android, macOS, iPhone,
 * Windows) et lisible hors connexion pour les pages déjà ouvertes.
 *
 * Stratégie : RÉSEAU D'ABORD, pour tout. Avec une connexion, chaque page,
 * feuille de style, script ou PDF est demandé au site, exactement comme sans
 * service worker : une modification poussée sur GitHub est visible dans
 * l'application dès sa publication. Au passage, une copie de la réponse est
 * rangée sur l'appareil ; elle ne sert que si le réseau ne répond pas. Une
 * page jamais ouverte, demandée hors connexion, affiche offline.html.
 *
 * Ne sont jamais interceptés : les autres sites (YouTube, Pyodide, webR...),
 * les envois de formulaires et les lectures par morceaux (vidéo, gros PDF).
 *
 * Ce fichier doit rester à la racine du site, sous le nom sw.js : les
 * applications déjà installées le cherchent à cette adresse.
 * Après une modification de offline.html ou des icônes, augmenter VERSION
 * pour que les appareils rechargent leur copie.
 */
'use strict';

const VERSION = 1;
const SOCLE = 'jm-socle-v' + VERSION;  // page hors connexion et icônes, rangées dès l'installation
const PAGES = 'jm-pages';              // pages consultées (nom lu aussi par offline.html)
const FICHIERS = 'jm-fichiers';        // styles, scripts, images, polices, index de recherche
const DOCUMENTS = 'jm-documents';      // PDF : diapositives, polycopiés, séries

// Nombre maximal de copies par catégorie : au-delà, les plus anciennes partent.
const PLAFONDS = { [PAGES]: 200, [FICHIERS]: 500, [DOCUMENTS]: 20 };
const TAILLE_MAX = 25 * 1024 * 1024;   // une réponse plus lourde n'est pas copiée

const HORS_LIGNE = '/offline.html';
const SOCLE_ADRESSES = [
  HORS_LIGNE,
  '/manifest.webmanifest',
  '/assets/app/icon-192.png',
  '/assets/app/icon-512.png',
  '/favicon.png'
];

self.addEventListener('install', (evenement) => {
  evenement.waitUntil((async () => {
    const cache = await caches.open(SOCLE);
    // Un fichier manquant ne doit pas empêcher l'installation : chacun à part.
    await Promise.all(SOCLE_ADRESSES.map((adresse) =>
      cache.add(new Request(adresse, { cache: 'reload' })).catch(() => {})
    ));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (evenement) => {
  evenement.waitUntil((async () => {
    const gardes = new Set([SOCLE, PAGES, FICHIERS, DOCUMENTS]);
    for (const nom of await caches.keys()) {
      if (nom.startsWith('jm-') && !gardes.has(nom)) await caches.delete(nom);
    }
    // Lance la requête de la page pendant que le service worker démarre.
    if (self.registration.navigationPreload) {
      try { await self.registration.navigationPreload.enable(); } catch (e) { /* facultatif */ }
    }
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (evenement) => {
  const requete = evenement.request;
  if (requete.method !== 'GET') return;
  const url = new URL(requete.url);
  if (url.origin !== self.location.origin) return;
  if (requete.headers.has('range')) return;
  if (url.pathname === '/sw.js') return;

  const navigation = requete.mode === 'navigate';
  let boite = FICHIERS;
  if (/\.pdf$/i.test(url.pathname)) boite = DOCUMENTS;
  else if (navigation || requete.destination === 'document' ||
           requete.destination === 'iframe' || requete.destination === 'frame') boite = PAGES;

  evenement.respondWith(reseauDabord(evenement, boite, navigation));
});

async function reseauDabord(evenement, boite, navigation) {
  const requete = evenement.request;
  try {
    let reponse = navigation ? await evenement.preloadResponse : undefined;
    if (!reponse) reponse = await fetch(requete);
    if (aGarder(reponse)) {
      const copie = reponse.clone();
      evenement.waitUntil(ranger(boite, requete, copie));
    }
    return reponse;
  } catch (erreur) {
    // Pas de réseau : la copie, si elle existe, sinon la page hors connexion.
    let copie = await caches.match(requete);
    if (!copie && navigation) copie = await copieVoisine(requete.url);
    if (copie) return copie;
    if (navigation) {
      const horsLigne = await caches.match(HORS_LIGNE);
      if (horsLigne) return horsLigne;
    }
    return Response.error();
  }
}

// Une même page s'ouvre sous plusieurs adresses : /cours/x/, /cours/x/index.html,
// /cours/x, avec ou sans paramètres. Hors connexion, on essaie chacune.
async function copieVoisine(adresse) {
  const url = new URL(adresse);
  url.search = '';
  const base = url.href;
  const variantes = [base];
  if (url.pathname.endsWith('/')) variantes.push(base + 'index.html');
  else if (url.pathname.endsWith('/index.html')) variantes.push(base.slice(0, -'index.html'.length));
  else if (!/\.[a-z0-9]+$/i.test(url.pathname)) variantes.push(base + '/', base + '/index.html');
  for (const variante of variantes) {
    const copie = await caches.match(variante);
    if (copie) return copie;
  }
  return undefined;
}

function aGarder(reponse) {
  if (!reponse || reponse.status !== 200 || reponse.type !== 'basic' || reponse.redirected) {
    return false;
  }
  const longueur = Number(reponse.headers.get('content-length') || 0);
  if (longueur > TAILLE_MAX) return false;
  return !/no-store/i.test(reponse.headers.get('cache-control') || '');
}

async function ranger(boite, requete, reponse) {
  try {
    const cache = await caches.open(boite);
    await cache.put(requete, reponse);
    const plafond = PLAFONDS[boite];
    if (!plafond) return;
    const cles = await cache.keys();  // de la plus ancienne à la plus récente
    for (let i = 0; i < cles.length - plafond; i++) await cache.delete(cles[i]);
  } catch (e) {
    // Espace plein, navigation privée... : on renonce simplement à la copie.
  }
}
