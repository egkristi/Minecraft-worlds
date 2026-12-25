// SPDX-License-Identifier: Apache-2.0
// Det kartet regner ut uten å tegne: hva en lenke peker på, og forslagene folk sender inn.
// Testes av tests/enhet/test_nettkart.py.
(function (rot) {
  "use strict";

  const LINJER = ["veg", "kai"], FLATER = ["hus", "fjern_hus"];

  const UKJENT = "Valgt punkt", MAKS_ADRESSE = 7000;  // GitHub avviser lengre adresser enn omtrent 8000 tegn

  // ------------------------------------------------------------ steder og lenker
  // Det kartet kan vise og skjule: knappen, og navnetypene fra stedsnavnregisteret som hører til.
  const GRUPPER = {
    bygd: ["Bygder", "By", "Tettsted", "Tettbebyggelse", "Bygdelag (bygd)", "Grend", "Kirke", "Ferjekai", "Flyplass"],
    fjell: ["Fjell", "Fjell", "Topp", "Ås", "Isbre", "Dal"],
    vann: ["Sjø og vann", "Fjord", "Sund i sjø", "Øy i sjø", "Vik i sjø", "Nes i sjø", "Vann", "Tjern", "Fyrlykt"],
    oppdrett: ["Oppdrettsanlegg"],
    liv: ["Dyr og båter"],
    rute: ["Båtruter"],
    avvik: ["Avvik"],
  };
  const gruppe = slag => Object.keys(GRUPPER).find(g => GRUPPER[g].includes(slag, 1));

  // Oppføringene i kart/*.json som {navn, x, y, z, id, til}. til er utsiktspunktet kommandoen går til.
  const fraSted = q => ({navn: q[0] + (q[1] ? " / " + q[1] : ""), x: q[3], y: q[4], z: q[5], id: q[7]});
  const fraLiv = ([navn, x, z, ...r]) =>
    ({navn, x, y: r[1] || 60, z, til: r.length >= 3 ? r.slice(0, 3) : null, id: r[3] || 0, liv: true});
  // Et avvik fra kart/avvik/*.json: [slag, x, y, z, tekst]. a.slag[slag] er navnet, og det verdenen er målt mot.
  const fraAvvik = (a, [slag, x, y, z, tekst]) =>
    ({navn: a.slag[slag][0], x, y, z, under: `${tekst}. Målt mot ${a.slag[slag][1]}, ${a.maalt}.`});
  const livgruppe = q => String(q[6] || "").startsWith("anlegg-") ? "oppdrett" : "liv";

  // Et sted har nummeret i stedsnavnregisteret, et anlegg nummeret i Akvakulturregisteret og en båt navnet på ruta. De er de
  // samme i neste utgave av verdenen. Kart fra før det har bare navn og koordinater på dyr og båter.
  const nokkel = p => String(p.id || p.x + "," + p.z + (p.liv ? "," + encodeURIComponent(p.navn) : ""));

  const lesNavn = t => { try { return decodeURIComponent(t); } catch { return ""; } };

  // Det en lenke peker på, eller null når det ikke finnes i denne utgaven. Et punkt som er et sted eller et dyr, får navnet,
  // høyden og utsiktspunktet tilbake. flyttet er sann når det samme anlegget eller den samme båten er et annet sted nå.
  function finnPunkt(d, tekst) {
    if (/^\d+$/.test(tekst)) {
      const q = d.steder.find(q => q[7] == tekst);
      return q ? fraSted(q) : null;
    }
    if (/^[a-z][a-z0-9-]*$/.test(tekst)) {
      const q = d.liv.find(q => q[6] == tekst);
      return q ? fraLiv(q) : null;
    }
    const m = /^(\d+),(\d+)(?:,(.*))?$/.exec(tekst);
    if (!m) return null;
    const x = +m[1], z = +m[2];
    if (x >= d.bredde || z >= d.hoyde) return null;
    const navn = lesNavn(m[3] || ""), her = d.liv.filter(q => q[1] == x && q[2] == z);
    const liv = her.find(q => q[0] == navn) || her[0];
    if (liv && (m[3] || !d.steder.some(q => q[3] == x && q[5] == z))) return fraLiv(liv);
    if (m[3]) {  // en gammel lenke til noe som har flyttet seg, eller som ikke er der lenger
      const samme = d.liv.filter(q => q[0] == navn);
      return samme.length == 1 ? {...fraLiv(samme[0]), flyttet: true} : null;
    }
    const sted = d.steder.find(q => q[3] == x && q[5] == z);
    return sted ? fraSted(sted) : {navn: UKJENT, x, y: 318, z};
  }

  // ------------------------------------------------------------ søk
  // Navnet på det nærmeste stedet som ikke er et nes, en vik eller mindre.
  function naer(d, x, z) {
    let best = null, r = Infinity;
    for (const q of d.steder) {
      const a = (q[3] - x) ** 2 + (q[5] - z) ** 2;
      if (q[6] <= 3 && a < r) [best, r] = [q[0], a];
    }
    return best;
  }

  // Alt som er synlig og passer med teksten, som {navn, under, punkt, rute}. Uten tekst kommer de største stedene og rutene.
  function sok(d, tekst, vis, maks = 120) {
    const k = tekst.trim().toLowerCase(), passer = (...t) => t.join(" ").toLowerCase().includes(k), ut = [];
    const ruter = d.ruter || [], baat = r => d.liv.find(q => q[0] == r.navn), a = d.avvik;
    if (vis.avvik && a) for (const q of a.avvik) {
      const p = fraAvvik(a, q);
      if (passer(p.navn, p.under)) ut.push({navn: p.navn, under: q[4], punkt: p, slag: q[0]});
    }
    for (const q of d.steder)
      if (vis[gruppe(q[2])] && (k ? passer(q[0], q[1]) : q[6] <= 2))
        ut.push({navn: q[0], under: [q[1], q[2]].filter(Boolean).join(", "), punkt: fraSted(q)});
    if (vis.rute) for (const r of ruter) {
      const stopp = r.stopp.map(q => q[0]), b = baat(r);
      if (passer(r.navn, "båtrute", ...stopp))
        ut.push({navn: r.navn, under: "Båtrute: " + stopp.join(", "), punkt: b ? fraLiv(b) : null, rute: r});
    }
    if (k) for (const q of d.liv) {
      const g = livgruppe(q);
      if (!vis[g] || (vis.rute && ruter.some(r => r.navn == q[0])) || !passer(q[0], q[6] || "")) continue;
      const sted = naer(d, q[1], q[2]), nr = g == "oppdrett" ? "Lokalitet " + q[6].slice(7) : "";
      ut.push({navn: q[0], under: [nr, sted && "Ved " + sted].filter(Boolean).join(", "), punkt: fraLiv(q)});
    }
    return ut.slice(0, maks);
  }

  // ------------------------------------------------------------ forslag
  // En rettelse kan bygges rett inn i verdenen, og er gyldig etter rettelser.schema.json. En observasjon er bare tekst.
  // gps(x, z) gir [breddegrad, lengdegrad]. punkter er [x, z] i blokker.
  function lagForslag(slag, tekst, sted, punkter, gps) {
    tekst = tekst.trim();
    const grader = ([x, z]) => gps(x, z).reverse().map(v => +v.toFixed(6));
    const [lon, lat] = grader(punkter[0]);
    if (slag == "annet") {
      if (!tekst) throw new Error("Skriv hva som er galt.");
      return {slag, tekst, sted: sted == UKJENT ? "" : sted, lat, lon};
    }
    let geometry;
    if (slag == "skilt") {
      if (!tekst) throw new Error("Skriv navnet som skal stå på skiltet.");
      geometry = {type: "Point", coordinates: [lon, lat]};
    } else if (FLATER.includes(slag)) {
      const r = 6 / 111320, c = Math.cos(lat * Math.PI / 180);  // 12 x 12 meter rundt punktet
      geometry = {type: "Polygon", coordinates: [[[-1, -1], [1, -1], [1, 1], [-1, 1], [-1, -1]].map(
        ([a, b]) => [+(lon + a * r / c).toFixed(6), +(lat + b * r).toFixed(6)])]};
    } else if (LINJER.includes(slag)) {
      const linje = punkter.map(grader).filter((q, i, a) => !i || q[0] != a[i - 1][0] || q[1] != a[i - 1][1]);
      if (linje.length < 2) throw new Error("Tegn minst to punkter.");
      geometry = {type: "LineString", coordinates: linje};
    } else throw new Error("Ukjent slag: " + slag);
    const properties = {type: slag};
    if (tekst) properties.navn = tekst;
    if (sted != UKJENT) properties.sted = sted;
    return {slag, tekst, sted: sted == UKJENT ? "" : sted, lat, lon, rettelse: {type: "Feature", properties, geometry}};
  }

  const geojson = forslag => JSON.stringify(
    {type: "FeatureCollection", features: forslag.filter(f => f.rettelse).map(f => f.rettelse)}, null, 1);

  // Saken på GitHub. Er tegningene for lange til adressen, må filen legges ved, og vedlegg er sann.
  function sak(forslag, verden) {
    const obs = forslag.filter(f => !f.rettelse), tegnet = forslag.length - obs.length;
    const del = (ovs, t) => `### ${ovs}\n\n${t}`;
    const lag = vedlegg => {
      const ut = [];
      if (obs.length) ut.push(del("Observasjoner", obs.map(
        f => `- ${f.tekst} (${[f.sted, `${f.lat}, ${f.lon}`].filter(Boolean).join(", ")})`).join("\n")));
      if (tegnet) ut.push(del("Rettelser", vedlegg ? "Dra filen som ble lastet ned, hit." : "```json\n" + geojson(forslag) + "\n```"));
      return "https://github.com/egkristi/Minecraft-worlds/issues/new?title=" + encodeURIComponent("Forslag til " + verden) +
        "&body=" + encodeURIComponent(ut.join("\n\n"));
    };
    const adresse = lag(false);
    return adresse.length <= MAKS_ADRESSE || !tegnet ? {adresse, vedlegg: false} : {adresse: lag(true), vedlegg: true};
  }

  const ut = {LINJER, UKJENT, GRUPPER, gruppe, livgruppe, fraSted, fraLiv, fraAvvik, nokkel, finnPunkt, sok, lagForslag, geojson, sak};
  if (typeof module == "object") module.exports = ut;
  else rot.Kartlogikk = ut;
})(this);
