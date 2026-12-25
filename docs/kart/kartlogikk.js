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

  // ------------------------------------------------------------ reiser med båt
  // Blokker på ett steg, som er et halvt sekund. Fart på flat mark og i robåt etter minecraft.wiki/w/Transportation.
  const GANGE = 4.317 / 2, ROING = 8 / 2, MINUTT = 120;
  const OMSTIGNING = 1.3;  // så mye lenger enn luftlinja det regnes med at det er mellom to kaier på samme sted

  // Landet i grove celler, som {W, H, c, land}. Regnes ut én gang for hvert kart.
  function landet(d) {
    if (!d.land || d.landet) return d.landet;
    const {celle: c, bredde: W, hoyde: H, biter} = d.land, b = atob(biter), land = new Uint8Array(W * H);
    for (let i = 0; i < W * H; i++) land[i] = b.charCodeAt(i >> 3) >> (7 - (i & 7)) & 1;
    return d.landet = {W, H, c, land};
  }

  // Blokker fra punktet til hver celle, bare over land når paa er 1, og bare over sjø og vann når den er 0. Punktet flyttes
  // til den nærmeste cellen av riktig slag, høyst tre celler unna.
  function avstander({W, H, c, land}, p, paa) {
    const d = new Float32Array(W * H).fill(Infinity), x0 = Math.floor(p.x / c), z0 = Math.floor(p.z / c);
    let fra = -1, best = 3.5;
    for (let z = Math.max(0, z0 - 3); z <= Math.min(H - 1, z0 + 3); z++)
      for (let x = Math.max(0, x0 - 3); x <= Math.min(W - 1, x0 + 3); x++) {
        const r = Math.hypot(x - x0, z - z0);
        if (land[z * W + x] == paa && r < best) [fra, best] = [z * W + x, r];
      }
    if (fra < 0) return d;
    d[fra] = best * c;
    // Bøtter på en halv celle. Alle stegene er lengre enn det, så cellene i en bøtte påvirker ikke hverandre.
    const botter = [[]], legg = i => (botter[Math.floor(2 * d[i] / c)] ??= []).push(i), ferdig = new Uint8Array(W * H);
    legg(fra);
    for (let n = 0; n < botter.length; n++) for (const i of botter[n] || []) {
      if (ferdig[i]) continue;
      ferdig[i] = 1;
      const x = i % W, z = (i - x) / W;
      for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) {
        const nx = x + dx, nz = z + dz, j = nz * W + nx;
        if (!(dx || dz) || nx < 0 || nz < 0 || nx >= W || nz >= H || land[j] != paa) continue;
        const v = d[i] + c * Math.hypot(dx, dz);
        if (v < d[j] - 1e-3) { d[j] = v; legg(j); }
      }
    }
    return d;
  }
  // Den korteste avstanden i cellene rundt et punkt. Kaia kan ligge i en celle som mest er sjø.
  const i_cellen = ({W, H, c}, a, x, z, rundt = 1) => {
    let best = Infinity;
    for (let k = -rundt; k <= rundt; k++) for (let j = -rundt; j <= rundt; j++) {
      const q = Math.floor(x / c) + j, r = Math.floor(z / c) + k;
      if (q >= 0 && r >= 0 && q < W && r < H) best = Math.min(best, a[r * W + q] + c * Math.hypot(j, k));
    }
    return best;
  };

  const rest = (a, b) => ((a % b) + b) % b;
  // Når båten går fra stoppet neste gang, og når den er framme ved det neste. klokke er båtklokka i steg, eller null når den
  // ikke er kjent. Da regnes det med halve tiden mellom to båter.
  function nesteTur(r, [steg, , , framme], tid, klokke) {
    const hvert = r.runde / r.antall;
    if (klokke == null) return {gaar: tid + hvert / 2, framme: tid + hvert / 2 + framme - steg, hvert};
    let vent = Infinity;
    for (let k = 0; k < r.antall; k++)
      vent = Math.min(vent, rest(steg - (klokke + Math.ceil(tid) + Math.floor(r.runde * k / r.antall)), r.runde));
    return {gaar: Math.ceil(tid) + vent, framme: Math.ceil(tid) + vent + framme - steg, hvert};
  }

  // Den raskeste turen med båt. start(rute, stopp) er stegene det tar å komme til kaia der, og slutt det samme fra kaia og
  // fram. Uendelig betyr at det ikke går. Gir null når ingen båt går dit, ellers {steg, deler}.
  function finnBaater(d, start, slutt, klokke = null) {
    const ruter = d.ruter || [], koe = [], sett = new Map(), id = (r, i) => r + ":" + i;
    let best = null;
    const legg = (r, i, tid, fra, tur) => {
      const n = id(r, i) + (tur ? "f" : "k"), gammel = sett.get(n);
      if (tid < (gammel ? gammel.tid : Infinity)) { const q = {r, i, tid, fra, tur}; sett.set(n, q); koe.push(q); }
    };
    ruter.forEach((r, a) => r.avganger && r.stopp.forEach((_, i) => legg(a, i, start(r, i), null, null)));
    while (koe.length) {
      let k = 0;
      for (let n = 1; n < koe.length; n++) if (koe[n].tid < koe[k].tid) k = n;
      const [q] = koe.splice(k, 1), r = ruter[q.r];
      if (best && q.tid >= best.steg) break;
      if (sett.get(id(q.r, q.i) + (q.tur ? "f" : "k")) != q || q.tid == Infinity) continue;
      if (q.tur) {  // gått i land
        const steg = q.tid + slutt(r, q.i);
        if (steg < (best ? best.steg : Infinity)) best = {steg, siste: q};
        ruter.forEach((s, a) => a != q.r && s.avganger && s.stopp.forEach((p, i) => {
          if (p[0] != r.stopp[q.i][0]) return;
          const [k1, k2] = [r.kai[q.i], s.kai[i]];
          legg(a, i, q.tid + (k1 && k2 ? OMSTIGNING * Math.hypot(k1[0] - k2[0], k1[2] - k2[2]) / GANGE : 0), q, null);
        }));
        continue;
      }
      for (const a of r.avganger) if (a[1] == q.i) {
        const retning = Math.sign(a[2] - a[1]), n = nesteTur(r, a, q.tid, klokke);
        for (let i = q.i + retning, nr = r.avganger.indexOf(a); ; i += retning, nr++) {
          const framme = n.framme + r.avganger[nr][3] - a[3];
          legg(q.r, i, framme, q, {gaar: n.gaar, framme, hvert: n.hvert, mot: a[2]});
          if (i == a[2]) break;
        }
      }
    }
    if (!best || best.steg == Infinity) return null;
    const deler = [];
    for (let q = best.siste; q; q = q.fra) if (q.tur) {
      const r = ruter[q.r], fra = q.fra;
      deler.unshift({rute: r.navn, nr: q.r, fra: r.stopp[fra.i][0], til: r.stopp[q.i][0], mot: r.stopp[q.tur.mot][0], kai: r.kai[fra.i],
        i_land: r.kai[q.i], paa_kaia: fra.tid, gaar: q.tur.gaar, framme: q.tur.framme, hvert: q.tur.hvert});
    }
    return {steg: best.steg, deler};
  }

  const LANGT = 2500;  // blokker til fots til en annen kai enn den nærmeste, når det ikke går båt fra den. 10 km i 1:4

  // Fra ett sted til et annet: til fots til den nærmeste kaia, med båt, og til fots fram fra kaia nærmest målet. gaa og ro er
  // blokker hele veien uten rutebåt, eller null når det ikke går. {baat, gaa, ro, til_kai, fra_kai}
  function reise(d, fra, til, klokke = null) {
    const l = landet(d);
    if (!l) return null;
    const a = avstander(l, fra, 1), b = avstander(l, til, 1), ved = (q, r, i) => r.kai[i] ? i_cellen(l, q, r.kai[i][0], r.kai[i][2]) : Infinity;
    const hel = v => v == Infinity ? null : v, sjo = avstander(l, fra, 0);
    const bare = q => {  // kaiene ved stoppet nærmest q
      let naermest = null, v = Infinity;
      for (const r of d.ruter) r.stopp.forEach((s, i) => { const w = ved(q, r, i); if (w < v) [naermest, v] = [s[0], w]; });
      return (r, i) => r.stopp[i][0] == naermest ? ved(q, r, i) / GANGE : Infinity;
    };
    const alle = q => (r, i) => { const w = ved(q, r, i); return w <= LANGT ? w / GANGE : Infinity; };
    const baat = finnBaater(d, bare(a), bare(b), klokke) || finnBaater(d, alle(a), alle(b), klokke);
    const ut = {baat, gaa: hel(i_cellen(l, a, til.x, til.z)), ro: hel(i_cellen(l, sjo, til.x, til.z, 3))};
    if (baat) {
      ut.til_kai = baat.deler[0].paa_kaia * GANGE;
      ut.fra_kai = (baat.steg - baat.deler.at(-1).framme) * GANGE;
    }
    return ut;
  }

  // Båtklokka slik den står i reiseboka, for eksempel «3 t 25 min», «3:25» eller «205 min», i steg. null når den ikke er skrevet.
  function lesKlokke(tekst) {
    const t = (tekst.match(/\d+/g) || []).map(Number);
    if (!t.length || t.length > 2) return null;
    return (t.length == 2 ? t[0] * 60 + t[1] : /t/i.test(tekst) ? t[0] * 60 : t[0]) * MINUTT;
  }
  const minutter = steg => Math.max(1, Math.round(steg / MINUTT));
  const varighet = steg => { const m = minutter(steg), r = m % 60; return m < 90 ? m + " min" : Math.floor(m / 60) + " t" + (r ? ` ${r} min` : ""); };

  // Punktene på rutelinja fra én kai til en annen.
  function strekning(r, fra, til) {
    const halv = r.linje.slice(0, Math.ceil(r.linje.length / 2) + 1);
    const naer = k => halv.reduce((b, q, i) => { const v = Math.hypot(q[0] - k[0], q[1] - k[2]); return v < b[0] ? [v, i] : b; }, [Infinity, 0])[1];
    const [a, b] = [naer(fra), naer(til)];
    return a <= b ? halv.slice(a, b + 1) : halv.slice(b, a + 1).reverse();
  }

  // ------------------------------------------------------------ høydeprofil
  // Høydene i kart/hoyder/*.bin etter utpakking, i blokker over havet. Hver rad er forskjeller, og de lave bytene kommer først.
  function lesHoyder({bredde: W, hoyde: H, celle}, b) {
    const n = W * H, h = new Int16Array(n);
    if (b.length != 2 * n) throw new Error("Høydefilen passer ikke til kartet.");
    for (let z = 0, i = 0; z < H; z++) for (let x = 0, rad = 0; x < W; x++, i++) {  // forskjellen fra venstre og over
      const t = b[i] | b[i + n] << 8;
      rad += t >> 1 ^ -(t & 1);
      h[i] = rad + (z ? h[i - W] : 0);
    }
    return {W, H, celle, h};
  }

  // Terrenget i rett linje mellom to punkter i blokker. s er meter per blokk. {lengde, punkter: [[meter, moh], ...], hoyest,
  // opp, ned, brattest}. Små ujevnheter regnes ikke som stigning, og brattest er i grader over minst 100 m.
  function profil({W, H, celle, h}, a, b, s) {
    const l = Math.hypot(b.x - a.x, b.z - a.z), n = Math.max(1, Math.min(2000, Math.ceil(l / celle)));
    const her = t => h[Math.min(H - 1, Math.max(0, Math.floor((a.z + (b.z - a.z) * t) / celle))) * W + Math.min(W - 1, Math.max(0, Math.floor((a.x + (b.x - a.x) * t) / celle)))] * s;
    const punkter = Array.from({length: n + 1}, (_, i) => [l * s * i / n, her(i / n)]);
    let opp = 0, ned = 0, fra = punkter[0][1], brattest = 0;
    for (const [, y] of punkter) if (Math.abs(y - fra) >= 10) { if (y > fra) opp += y - fra; else ned += fra - y; fra = y; }
    const steg = Math.max(1, Math.ceil(100 / (l * s / n || 1)));
    for (let i = steg; i <= n; i++)
      brattest = Math.max(brattest, Math.atan2(Math.abs(punkter[i][1] - punkter[i - steg][1]), punkter[i][0] - punkter[i - steg][0]) * 180 / Math.PI);
    return {lengde: l * s, punkter, hoyest: Math.max(...punkter.map(p => p[1])), opp, ned, brattest};
  }

  // ------------------------------------------------------------ egne steder og GPX
  // Egne steder er {navn, lat, lon}, og et spor er {navn, punkter: [[lat, lon], ...]}. De har GPS og ikke blokker, så de
  // gjelder i alle verdenene.
  const TEGN = {amp: "&", lt: "<", gt: ">", quot: '"', apos: "'"};
  const uten_xml = t => t.replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, (_, q) => q.replace(/&/g, "&amp;").replace(/</g, "&lt;"))
    .replace(/<[^>]*>/g, "").replace(/&(?:#(\d+)|#x([\da-f]+)|(\w+));/gi, (hel, d, h, n) =>
      d || h ? String.fromCodePoint(Math.min(0x10ffff, d ? +d : parseInt(h, 16))) : TEGN[n] ?? hel).trim();
  const til_xml = t => String(t).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));

  // Stedene og sporene i en GPX-fil. Punktene i et spor eller en rute med færre enn to gyldige punkter tas ikke med.
  function lesGpx(tekst) {
    if (!/<(\w+:)?gpx[\s>]/i.test(tekst)) throw new Error("Dette er ikke en GPX-fil.");
    const navn = t => { const m = /<(?:\w+:)?name>([\s\S]*?)<\/(?:\w+:)?name>/i.exec(t); return m ? uten_xml(m[1]) : ""; };
    const deler = (t, slag) => [...t.matchAll(new RegExp(`<(?:\\w+:)?${slag}(\\s[^>]*?)?(?:/>|>([\\s\\S]*?)</(?:\\w+:)?${slag}>)`, "gi"))].map(m => [m[1] || "", m[2] || ""]);
    const sted = a => {
      const tall = n => { const m = new RegExp(`\\s${n}\\s*=\\s*["']\\s*(-?[\\d.]+)`, "i").exec(a); return m ? +m[1] : NaN; };
      const [lat, lon] = [tall("lat"), tall("lon")];
      return Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? [lat, lon] : null;
    };
    const steder = deler(tekst, "wpt").map(([a, i]) => [sted(a), navn(i)]).filter(q => q[0])
      .map(([p, n], i) => ({navn: n || "Punkt " + (i + 1), lat: p[0], lon: p[1]}));
    const spor = [];
    for (const [hel, bit, punkt] of [["trk", "trkseg", "trkpt"], ["rte", null, "rtept"]])
      for (const [, i] of deler(tekst, hel)) {
        const n = navn(i.replace(/<(?:\w+:)?(trkseg|rtept)[\s\S]*/i, "")) || "Spor " + (spor.length + 1);
        for (const [, b] of bit ? deler(i, bit) : [["", i]]) {
          const punkter = deler(b, punkt).map(([a]) => sted(a)).filter(Boolean);
          if (punkter.length > 1) spor.push({navn: n, punkter});
        }
      }
    if (!steder.length && !spor.length) throw new Error("Det er ingen steder eller spor i filen.");
    return {steder, spor};
  }

  const lagGpx = ({steder = [], spor = []}) => `<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="Minecraft-worlds" xmlns="http://www.topografix.com/GPX/1/1">
${[...steder.map(q => `<wpt lat="${q.lat}" lon="${q.lon}"><name>${til_xml(q.navn)}</name></wpt>`),
    ...spor.map(q => `<trk><name>${til_xml(q.navn)}</name><trkseg>${q.punkter.map(p => `<trkpt lat="${p[0]}" lon="${p[1]}"/>`).join("")}</trkseg></trk>`)].join("\n")}
</gpx>
`;

  // Færre punkter der sporet er nesten rett, så det får plass i nettleseren. Avviket er høyst m meter.
  function forenkle(punkter, m = 5) {
    const kx = 111320 * Math.cos(punkter[0][0] * Math.PI / 180), ky = 111320, med = new Set([0, punkter.length - 1]);
    const koe = [[0, punkter.length - 1]];
    while (koe.length) {
      const [a, b] = koe.pop(), [y0, x0] = punkter[a], dx = (punkter[b][1] - x0) * kx, dy = (punkter[b][0] - y0) * ky, l2 = dx * dx + dy * dy;
      let best = m, nr = -1;
      for (let i = a + 1; i < b; i++) {
        const px = (punkter[i][1] - x0) * kx, py = (punkter[i][0] - y0) * ky, t = l2 ? Math.max(0, Math.min(1, (px * dx + py * dy) / l2)) : 0;
        const v = Math.hypot(px - t * dx, py - t * dy);
        if (v > best) [best, nr] = [v, i];
      }
      if (nr > 0) { med.add(nr); koe.push([a, nr], [nr, b]); }
    }
    return punkter.filter((_, i) => med.has(i)).map(p => p.map(v => +v.toFixed(6)));
  }

  // Det som er lagret i nettleseren, eller tomt når det er ødelagt.
  function lesMine(tekst) {
    const tall = p => Array.isArray(p) && p.length == 2 && p.every(Number.isFinite);
    try {
      const {steder = [], spor = []} = JSON.parse(tekst) || {};
      return {
        steder: steder.filter(q => q && typeof q.navn == "string" && tall([q.lat, q.lon])),
        spor: spor.filter(q => q && typeof q.navn == "string" && Array.isArray(q.punkter) && q.punkter.length > 1 && q.punkter.every(tall)),
      };
    } catch { return {steder: [], spor: []}; }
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

  const ut = {LINJER, UKJENT, GRUPPER, gruppe, livgruppe, fraSted, fraLiv, fraAvvik, nokkel, finnPunkt, sok, lagForslag, geojson, sak,
    GANGE, ROING, MINUTT, landet, avstander, finnBaater, reise, lesKlokke, minutter, varighet, strekning, lesGpx, lagGpx, forenkle, lesMine, lesHoyder, profil};
  if (typeof module == "object") module.exports = ut;
  else rot.Kartlogikk = ut;
})(this);
