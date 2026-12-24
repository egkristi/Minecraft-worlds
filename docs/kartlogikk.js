// SPDX-License-Identifier: Apache-2.0
// Det kartet regner ut uten å tegne: hva en lenke peker på, og forslagene folk sender inn.
// Testes av tests/enhet/test_nettkart.py.
(function (rot) {
  "use strict";

  const LINJER = ["veg", "kai"], FLATER = ["hus", "fjern_hus"];

  const UKJENT = "Valgt punkt", MAKS_ADRESSE = 7000;  // GitHub avviser lengre adresser enn omtrent 8000 tegn

  // ------------------------------------------------------------ steder og lenker
  // Oppføringene i kart/*.json som {navn, x, y, z, id, til}. til er utsiktspunktet kommandoen går til.
  const fraSted = q => ({navn: q[0] + (q[1] ? " / " + q[1] : ""), x: q[3], y: q[4], z: q[5], id: q[7]});
  const fraLiv = ([navn, x, z, ...til]) => ({navn, x, y: til[1] || 60, z, til: til.length == 3 ? til : null, liv: true});

  // Flere båter kan ligge ved samme kai, så lenker til dyr og båter har navnet med.
  const nokkel = p => String(p.id || p.x + "," + p.z + (p.liv ? "," + encodeURIComponent(p.navn) : ""));

  const lesNavn = t => { try { return decodeURIComponent(t); } catch { return ""; } };

  // Det en lenke peker på, eller null. Et punkt som er et sted eller et dyr, får navnet, høyden og utsiktspunktet tilbake.
  function finnPunkt(d, tekst) {
    if (/^\d+$/.test(tekst)) {
      const q = d.steder.find(q => q[7] == tekst);
      return q ? fraSted(q) : null;
    }
    const m = /^(\d+),(\d+)(?:,(.*))?$/.exec(tekst);
    if (!m) return null;
    const x = +m[1], z = +m[2];
    if (x >= d.bredde || z >= d.hoyde) return null;
    const her = d.liv.filter(q => q[1] == x && q[2] == z), liv = her.find(q => q[0] == lesNavn(m[3] || "")) || her[0];
    const sted = !m[3] && d.steder.find(q => q[3] == x && q[5] == z);
    return sted ? fraSted(sted) : liv ? fraLiv(liv) : {navn: UKJENT, x, y: 318, z};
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

  const ut = {LINJER, UKJENT, fraSted, fraLiv, nokkel, finnPunkt, lagForslag, geojson, sak};
  if (typeof module == "object") module.exports = ut;
  else rot.Kartlogikk = ut;
})(this);
