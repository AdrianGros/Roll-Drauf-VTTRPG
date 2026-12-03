/* Read-only token view. Only the selected, server-pinned presentation values are available here. */
(function () {
  'use strict';
  const R = window.VTTI18n.module();
  const ABILITIES = ['str', 'dex', 'con', 'int', 'wis', 'cha'];
  const ABILITY_NAMES = ['Stärke', 'Geschicklichkeit', 'Konstitution', 'Intelligenz', 'Weisheit', 'Charisma'];
  let display = null;
  const record = value => !!value && typeof value === 'object' && !Array.isArray(value);
  const literal = (tag, className, value) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (value !== undefined) node.textContent = String(value ?? '');
    return node;
  };
  const text = (source, params = {}, tag = 'span') => R.label(source, params, tag);
  const number = value => ({ number: Number(value) || 0 });
  const name = (slot, fallback) => ({ rule: slot, fallback: String(fallback ?? '') });
  const term = (kind, key, fallback) => ({ term: [kind, key], fallback: String(fallback ?? '') });
  const signed = value => value >= 0 ? `+${value}` : `−${Math.abs(value)}`;

  function resolve(ref) {
    let row, de = 'de', en = 'en';
    if (typeof ref.rule === 'string') row = display?.names?.[ref.rule];
    else if (Array.isArray(ref.term)) row = display?.terms?.[ref.term.join(':')];
    else if (Array.isArray(ref.abbr)) {
      row = display?.terms?.[ref.abbr.join(':')];
      de = 'deAbbreviation'; en = 'enAbbreviation';
    }
    if (!record(row) || typeof row[de] !== 'string') return { text: String(ref.fallback ?? ''), lang: null };
    if (R.locale() === 'de') return { text: row[de], lang: null };
    return typeof row[en] === 'string' && row[en]
      ? { text: row[en], lang: 'en' } : { text: row[de], lang: 'de' };
  }
  R.useResolver(resolve);

  function notice() {
    const node = document.getElementById('ssRulesNotice');
    const missing = !display || [...Object.values(display.names), ...Object.values(display.terms)].some(row =>
      !record(row) || !row.en || (row.deAbbreviation && !row.enAbbreviation));
    node.hidden = R.locale() !== 'en' || !missing;
  }
  window.addEventListener('vtt:displaychange', notice);

  function section(source) {
    const node = literal('section', 'ss-section');
    node.append(text(source, {}, 'h2'));
    return node;
  }
  function tags(nodes) {
    const list = literal('ul', 'ss-tags');
    nodes.forEach(node => { const item = literal('li', 'ss-tag'); item.append(node); list.append(item); });
    return list;
  }

  function render(sheet) {
    const payload = sheet.display;
    display = record(payload) && payload.schemaVersion === 1 && payload.locale === 'en'
      && /^[a-f0-9]{64}$/.test(payload.canonicalHash) && record(payload.names) && record(payload.terms) ? payload : null;
    const root = document.getElementById('ssSheet');
    if (/^#[0-9a-f]{6}$/i.test(sheet.accent || '')) root.style.setProperty('--ss-accent', sheet.accent);
    root.replaceChildren();
    const heading = document.getElementById('ssTitle');
    R.clear(heading); heading.textContent = String(sheet.name ?? '');
    R.setText(document.querySelector('title'), '{p0} · Geteilter Charakter · Roll Drauf VTT', { p0: String(sheet.name ?? '') });

    const overview = section('Überblick');
    const identity = literal('p'); identity.id = 'ssIdentity';
    const identities = [text('{name}', { name: name('species', sheet.species) }), text('{name}', { name: name('background', sheet.background) }),
      ...sheet.classes.map((entry, index) => text('{name} {level}', { name: name(`class:${index}`, entry.name), level: entry.level })),
      text('Stufe {level}', { level: sheet.level })];
    identities.forEach((node, index) => { if (index) identity.append(' · '); identity.append(node); });
    overview.append(identity, tags([
      text('TP {current} / {max}', { current: number(sheet.hitPoints.current), max: number(sheet.hitPoints.max) }),
      text('RK {value}', { value: number(sheet.armorClass) }), text('Initiative {value}', { value: signed(sheet.initiative) }),
      text('Bewegung {value} m', { value: number(sheet.speedMeters) }), text('Passive Wahrnehmung {value}', { value: number(sheet.passivePerception) }),
      text('Übungsbonus {value}', { value: signed(sheet.proficiencyBonus) }),
    ]));
    root.append(overview);

    const abilities = section('Attribute und Rettungswürfe'), grid = literal('div', 'ss-abilities');
    ABILITIES.forEach((key, index) => {
      const ability = sheet.abilities[key], save = sheet.saves[key], box = literal('div', 'ss-ability');
      const title = text('{name}', { name: term('abilities', key, ABILITY_NAMES[index]) }); title.className = 'ss-ability-name';
      const proficiency = save.proficient ? { ui: ' (geübt)' } : '';
      const score = text('Wert {p0}', { p0: number(ability.score) }); score.className = 'ss-ability-score';
      const savingThrow = text('Rettungswurf {p0}{p1}', { p0: signed(save.bonus), p1: proficiency }); savingThrow.className = 'ss-ability-save';
      box.append(title, literal('span', 'ss-ability-mod', signed(ability.modifier)), score, savingThrow);
      grid.append(box);
    });
    abilities.append(grid); root.append(abilities);

    const skills = section('Fertigkeiten'), list = literal('ul', 'ss-list');
    Object.entries(sheet.skills).forEach(([key, skill]) => {
      const item = literal('li', skill.proficiency !== 'none' ? 'is-proficient' : '');
      const proficiency = skill.proficiency === 'expertise' ? { ui: ' (Expertise)' } : skill.proficiency === 'proficient' ? { ui: ' (geübt)' } : '';
      item.append(text('{name}{proficiency}', { name: term('skills', key, skill.name), proficiency }), literal('span', '', signed(skill.bonus)));
      list.append(item);
    });
    skills.append(list); root.append(skills);
    if (sheet.feats.length) {
      const feats = section('Talente'); feats.append(tags(sheet.feats.map((value, index) => text('{name}', { name: name(`feat:${index}`, value) })))); root.append(feats);
    }

    const casting = Object.values(sheet.spellcasting.classes);
    if (casting.length || sheet.spells.length) {
      const spells = section('Zauberwirken');
      if (casting.length) {
        spells.append(tags(casting.map(entry => text('Zauber-SG {value}', { value: entry.saveDc }))
          .concat(casting.map(entry => text('Zauberangriff {value}', { value: signed(entry.attackBonus) })))));
        const slots = literal('p'); slots.append(text('Zauberplätze: {p0}', { p0: '' }));
        sheet.spellcasting.slots.forEach((count, index) => {
          if (!count) return;
          if (slots.childElementCount > 1) slots.append(' · ');
          slots.append(text('Grad {grade}: {count}', { grade: index + 1, count }));
        });
        if (slots.childElementCount > 1) spells.append(slots);
      }
      if (sheet.spells.length) spells.append(tags(sheet.spells.map((spell, index) => text('{name}{grade}', {
        name: name(`spell:${index}`, spell.name), grade: spell.level === 0 ? { ui: ' (Zaubertrick)' } : { ui: ' (Grad {grade})', params: { grade: spell.level } },
      }))));
      root.append(spells);
    }

    const gear = section('Ausrüstung');
    if (sheet.equipment.length) {
      const items = sheet.equipment.map((item, index) => {
        const node = literal('span');
        node.append(text('{name}{quantity}{equipped}', { name: String(item.name ?? ''), quantity: item.quantity > 1 ? ` ×${item.quantity}` : '', equipped: item.equipped ? { ui: ' (angelegt)' } : '' }));
        if (display?.names?.[`equipment:${index}`]) node.append(document.createElement('br'), text('Regelwerk: {name}', { name: name(`equipment:${index}`, item.name) }, 'small'));
        return node;
      });
      gear.append(tags(items));
    } else gear.append(text('Keine Gegenstände.', {}, 'p'));
    const coins = literal('p');
    Object.entries(sheet.coins || {}).forEach(([code, amount]) => {
      if (amount <= 0) return;
      if (coins.childElementCount) coins.append(', ');
      coins.append(text('{amount} {coin}', { amount: number(amount), coin: { abbr: ['coins', code], fallback: code } }));
    });
    if (coins.childElementCount) { const line = literal('p'); line.append(text('Münzen: {p0}', { p0: '' }), ...coins.childNodes); gear.append(line); }
    root.append(gear);
    const banner = text('Dies ist eine schreibgeschützte Ansicht. Notizen, Hintergrund und Besitzerdaten werden nicht geteilt.', {}, 'p');
    banner.className = 'ss-banner'; root.append(banner); root.hidden = false; notice();
  }

  async function start() {
    const status = document.getElementById('ssStatus');
    R.setText(status, 'Wird geladen …');
    let token;
    try { token = decodeURIComponent((location.hash || '').replace(/^#t=|^#/, '')); } catch (_) { token = ''; }
    if (!/^\d{1,9}-[A-Za-z0-9_-]{8,80}$/.test(token)) { R.setText(status, 'Dieser Link ist nicht (mehr) gültig.'); return; }
    try {
      const response = await fetch(`/api/srd-creator/shared/${encodeURIComponent(token)}`, { credentials: 'omit', referrerPolicy: 'no-referrer' });
      if (!response.ok) throw new Error(String(response.status));
      render(await response.json()); R.clear(status); status.textContent = '';
    } catch (error) { console.error('Shared sheet could not load:', error?.message); R.setText(status, 'Dieser Link ist nicht (mehr) gültig.'); }
  }
  R.setText(document.querySelector('title'), 'Geteilter Charakter · Roll Drauf VTT');
  R.setText(document.getElementById('ssTitle'), 'Charakter');
  for (const [id, source] of [['ssKicker', 'Roll Drauf VTT · Geteilter Charakter (nur Ansicht)'],
    ['ssRulesNotice', 'Einige Regelnamen und Regeltexte sind derzeit nur auf Deutsch verfügbar.'],
    ['ssRulesSource', 'Regeln: Systemreferenzdokument 5.2.1 (Deutsch).'], ['ssLicense', 'CC BY 4.0 · Quellenangabe und Lizenz']]) R.setText(document.getElementById(id), source);
  const settings = document.getElementById('vttDisplayOpen');
  settings.textContent = globalThis.VTTUi('Einstellungen'); settings.setAttribute('aria-label', settings.textContent);
  settings.addEventListener('click', () => window.VTTDisplay.open());
  start();
})();
