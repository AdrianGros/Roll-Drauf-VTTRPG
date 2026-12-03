globalThis.VTTUi ||= (source,parameters={}) => globalThis.VTTI18n?.literal(source,parameters) ?? source.replace(/\{([a-zA-Z0-9_]+)\}/g,(m,k)=>Object.prototype.hasOwnProperty.call(parameters,k)?String(parameters[k]):m);
globalThis.VTTUiHTML ||= source => globalThis.VTTUi(source).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
/* Level, experience and level-up wizard of an SRD character sheet.
 * Relies on globals of character-sheet.html: auth, srdCreatorData, srdSubclassNames.
 *
 * FV01 S3 (rules language). Module text is bound to its authored source through VTTI18n.module() and
 * follows the rules language in place: a switch rewrites bound leaves/attributes only. It never calls
 * render(), changes the wizard, confirmation, tokens or pending inputs, and initiates no write.
 * - Rule names (classes, subclasses, features, feats, spells, weapons, class options, abilities, skills,
 *   languages, weapon masteries) are canonical references by identity, resolved through SrdRulesDisplay.
 * - Server prerequisites/costs/reasons/grants.source/blockers, history notes and other user text stay
 *   literal without a language claim. Nothing is ever looked up by a display string.
 * - Notices and errors are stored as descriptors and rendered as bindings.
 * - Subclass rule previews are islands of fetched rule text; on a switch each is rebuilt off-DOM and
 *   swapped only while none of its descendants holds focus (deferred until focus leaves). */
(function () {
  'use strict';

  const own = (object, key) => !!object && Object.prototype.hasOwnProperty.call(object, key);
  const ABILITIES = ['str', 'dex', 'con', 'int', 'wis', 'cha'];
  // Canonical German fallbacks; the displayed name is the canonical ability term by key (identity).
  const ABILITY_FALLBACK = { str: 'Stärke', dex: 'Geschicklichkeit', con: 'Konstitution', int: 'Intelligenz', wis: 'Weisheit', cha: 'Charisma' };
  // Authored sources; resolved in the rules language whenever they are bound.
  const CHOICE_LABELS = {
    'primal-order': "Heilige Rolle", 'divine-order': "Heilige Rolle", 'fighting-style': "Kampfstil-Talent",
    'weapon-mastery': "Waffenbeherrschung", 'eldritch-invocations': "Schauerliche Anrufungen",
    'thieves-cant-language': "Zusätzliche Sprache (Diebessprache)", 'deft-explorer-languages': "Geschickter Erkunder: Sprachen",
    'draconic-ancestry': "Drakonische Abstammung", lineage: "Abstammung", 'spellcasting-ability': "Zauberattribut",
    'keen-senses': "Scharfe Sinne: Fertigkeit", metamagic: "Metamagie",
  };
  const OPTION_LABELS = { magician: "Magier", warden: "Wächter", protector: "Beschützer", thaumaturge: "Thaumaturg" };
  const ERRORS = {
    forbidden: "Dafür fehlt dir die Berechtigung.",
    not_ready: "Für den nächsten Stufenaufstieg fehlen Erfahrungspunkte oder die Freigabe der Spielleitung.",
    max_level: "Stufe 20 ist bereits erreicht.",
    level_conflict: "Der Charakter hat sich inzwischen verändert. Lade den Bogen neu.",
    level_up_incomplete: "Der Stufenaufstieg ist noch nicht vollständig.",
    invalid_xp: "Erfahrungspunkte müssen eine ganze Zahl sein.",
    invalid_target: "Die Zielstufe muss zwischen 1 und 20 liegen.",
    invalid_mode: "Ungültiger Modus.",
    min_level: "Stufe 1 kann nicht weiter zurückgenommen werden.",
    level_down_incomplete: "Die Stufe lässt sich nicht sauber zurücknehmen.",
  };
  // The known API codes of VTTI18n.error (display-preferences.js), as authored sources.
  const KNOWN_ERRORS = {
    not_found: 'Das wurde nicht gefunden.', 'not found': 'Das wurde nicht gefunden.',
    version_conflict: 'Der Eintrag wurde inzwischen geändert. Bitte neu laden.', 'source-changed': 'Der Eintrag wurde inzwischen geändert. Bitte neu laden.',
    table_context_required: 'Bitte über den Kampagnen-Hub erneut am Tisch Platz nehmen.', table_context_invalid: 'Bitte über den Kampagnen-Hub erneut am Tisch Platz nehmen.',
    request_in_progress: 'Die Aktion wird noch verarbeitet. Bitte kurz warten.', action_catalog_changed: 'Die verfügbaren Aktionen haben sich geändert. Bitte neu laden.',
  };
  const GENERIC_FAILURE = 'Die Änderung ist fehlgeschlagen.';
  const REFERENCE_KEYS = ['rule', 'term', 'abbr', 'price', 'de'];
  const SINGLE_PLACEHOLDER = /^\{[a-zA-Z0-9_]+\}$/;

  let current = null;
  let previewToken = 0;

  const rules = () => globalThis.VTTI18n?.module?.() || null;
  const rulesLocale = () => (rules()?.locale?.() === 'en' ? 'en' : 'de');

  function hasReference(params) {
    return Object.values(params || {}).some((value) => !!value && typeof value === 'object'
      && (REFERENCE_KEYS.some((name) => own(value, name)) || (own(value, 'ui') && hasReference(value.params))));
  }

  // A literal element: user, stored or server text, shown as is, without a language claim.
  function element(tag, className, literal) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (literal !== undefined) node.textContent = String(literal ?? '');
    return node;
  }

  // Binds the text of a fresh leaf (no element children) to an authored source.
  function bindLeaf(node, source, params = {}) {
    const R = rules();
    if (R) R.setText(node, source, params);
    else node.textContent = globalThis.VTTUi(source, plain(params));
    return node;
  }

  function bindAttr(node, attribute, source, params = {}) {
    const R = rules();
    if (R) R.setAttr(node, attribute, source, params);
    else node.setAttribute(attribute, globalThis.VTTUi(source, plain(params)));
    return node;
  }

  // Fallback without the module API only: parameters as plain text.
  function plain(params) {
    const out = {};
    for (const [key, value] of Object.entries(params || {})) {
      if (value && typeof value === 'object') {
        if (own(value, 'ui')) out[key] = globalThis.VTTUi(value.ui, plain(value.params));
        else if (own(value, 'number')) out[key] = String(value.number);
        else if (own(value, 'de')) out[key] = String(value.de);
        else out[key] = String(value.fallback ?? '');
      } else out[key] = value;
    }
    return out;
  }

  // One bound text element. A template that is a single reference, or contains no reference, binds the
  // leaf itself (a lone reference also sets the element's lang). Words mixed with references become a
  // label whose <bdi> parts keep their own language.
  function text(tag, className, source, params = {}) {
    const R = rules();
    let node;
    if (R && hasReference(params) && !SINGLE_PLACEHOLDER.test(source)) node = R.label(source, params, tag);
    else node = bindLeaf(document.createElement(tag), source, params);
    if (className) node.className = className;
    return node;
  }

  // <option> keeps its explicit value; its text is a bound leaf (an option cannot hold markup).
  function option(value, source, params = {}) {
    const node = element('option');
    node.value = String(value);
    return bindLeaf(node, source, params);
  }

  function button(source, className, onClick, params) {
    const node = element('button', className || 'srd-prog-btn');
    node.type = 'button';
    bindLeaf(node, source, params);
    node.addEventListener('click', onClick);
    return node;
  }

  // The <label> wrapper is never bound; its first child span owns the text.
  function labelled(source, control, params) {
    const wrap = element('label', 'srd-prog-field');
    wrap.append(text('span', 'srd-prog-field-label', source, params), control);
    return wrap;
  }

  // Values (literals or {ui}/reference parameters) joined by ' · ' into an existing leaf. Purely literal
  // content releases the binding and is written as text.
  function fillJoined(node, values) {
    const list = values.filter((value) => value !== null && value !== undefined && value !== '');
    const R = rules();
    if (R && list.some((value) => typeof value === 'object')) {
      const params = {};
      list.forEach((value, index) => { params[`p${index}`] = value; });
      R.setText(node, list.map((_value, index) => `{p${index}}`).join(' · '), params);
      return node;
    }
    R?.clear?.(node, 'text');
    node.textContent = list.map((value) => (typeof value === 'object' ? plain({ v: value }).v : String(value))).join(' · ');
    return node;
  }

  // ------------------------------------------------------- identity references

  const abilityRef = (key) => ({ term: ['abilities', key], fallback: ABILITY_FALLBACK[key] || String(key) });
  const choiceRef = (id) => (own(CHOICE_LABELS, id) ? { ui: CHOICE_LABELS[id] } : String(id).replace(/-/g, ' '));
  const optionRef = (id) => (own(OPTION_LABELS, id) ? { ui: OPTION_LABELS[id] } : String(id).replace(/-/g, ' '));

  function classEntry(classKey) {
    return srdCreatorData.classes.find((entry) => entry.classKey === classKey);
  }

  // A canonical class by classKey; homebrew or unknown classes stay literal.
  function classRef(classKey, fallback) {
    const entry = (typeof srdCreatorData === 'undefined' ? null : srdCreatorData)?.classes?.find((candidate) => candidate.classKey === classKey);
    const name = String(fallback ?? entry?.name ?? classKey ?? '');
    return entry && !entry.homebrew && entry.id ? { rule: entry.id, fallback: name } : name;
  }

  const ruleRef = (id, fallback) => (typeof id === 'string' && id ? { rule: id, fallback: String(fallback ?? '') } : String(fallback ?? ''));

  function subclassName(id) {
    return (typeof srdSubclassNames !== 'undefined' && srdSubclassNames[id]) || String(id).split('subclass-').pop().replace(/-/g, ' ');
  }

  function base(path) {
    return `/api/srd-creator/characters/${current.character.id}${path}`;
  }

  // ------------------------------------------------------- notices and errors

  // A failure as a descriptor: a panel or known API code shows its authored text in the rules language.
  // Otherwise the server message stays literal without a language claim: alone in German rules, after the
  // authored generic sentence in English rules; without a message the generic sentence is shown.
  function failure(error) {
    const code = typeof error?.apiError === 'string' ? error.apiError : '';
    if (code && own(ERRORS, code)) return { kind: 'failure', code, source: ERRORS[code] };
    if (code && own(KNOWN_ERRORS, code)) return { kind: 'failure', code, source: KNOWN_ERRORS[code] };
    const message = typeof error?.apiMessage === 'string' ? error.apiMessage.trim() : '';
    return { kind: 'failure', code: code || 'unknown', message };
  }

  const localFailure = (source, params) => ({ kind: 'failure', code: 'local', source, params });

  function failureNode(content) {
    const box = element('span');
    box.dataset.progError = content.code || 'unknown';
    if (content.source) {
      box.append(text('span', '', content.source, content.params || {}));
      return box;
    }
    if (!content.message) {
      box.append(text('span', '', GENERIC_FAILURE));
      return box;
    }
    // Toggled by the sheet's locale-only sync on a switch; never rebuilt.
    const lead = element('span');
    lead.dataset.sheetLocaleOnly = 'en';
    lead.hidden = rulesLocale() !== 'en';
    lead.append(text('span', '', GENERIC_FAILURE), document.createTextNode(' '));
    const server = element('span', '', content.message);
    server.dataset.progServerMessage = '';
    box.append(lead, server);
    return box;
  }

  // FV01 S5: a code-keyed server diagnostic. A known code gets its authored generic lead, shown in English
  // rules only and toggled (never rebuilt) by the sheet's locale-only sync; the server text stays the exact
  // detail, once, without a language claim. Unknown or code-less items are the literal message as before.
  function diagnosticRow(tag, className, view) {
    if (!view?.known) return null;
    const row = element(tag, className);
    if (view.code) row.dataset.diagnosticCode = view.code;
    const lead = element('span');
    lead.dataset.sheetLocaleOnly = 'en';
    lead.hidden = rulesLocale() !== 'en';
    lead.append(text('span', '', view.lead), document.createTextNode(' '));
    const detail = element('span', '', view.detail);
    detail.dataset.diagnosticDetail = '';
    row.append(lead, detail);
    return row;
  }

  function blockerNode(blocker) {
    let view = null;
    try { view = globalThis.SrdRulesDisplay?.diagnostic?.(blocker) || null; } catch (error) { console.error(error); }
    return diagnosticRow('div', 'srd-prog-warn', view) || element('div', 'srd-prog-warn', blocker?.message);
  }

  function multiclassReasonNode(option) {
    let view = null;
    try { view = globalThis.SrdRulesDisplay?.multiclassReason?.(option) || null; } catch (error) { console.error(error); }
    return diagnosticRow('li', null, view) || element('li', null, option?.reason);
  }

  // '' | {source, params} (authored) | failure | string (literal).
  function contentNode(content) {
    if (!content) return null;
    if (typeof content === 'string') return element('span', '', content);
    if (content.kind === 'failure') return failureNode(content);
    return text('span', '', content.source, content.params || {});
  }

  function fillStatus(node, content, isError) {
    rules()?.clear?.(node);
    node.replaceChildren();
    node.className = `srd-prog-status${isError ? ' is-error' : ''}`;
    const child = contentNode(content);
    if (child) node.append(child);
  }

  function setStatus(content, isError) {
    const node = document.getElementById('srdProgStatus');
    if (node) fillStatus(node, content, isError);
  }

  // ----------------------------------------------------------------- overview

  function progressBar(status) {
    const wrap = element('div', 'srd-prog-bar');
    const params = {
      a: { ui: 'Stufe {level} · {xp} EP', params: { level: status.level, xp: { number: Number(status.xp || 0) } } },
      b: '',
      c: status.mode === 'milestone' ? { ui: ' · Meilensteine' } : '',
    };
    let percent = 100;
    if (status.nextLevelXp != null) {
      const span = Math.max(status.nextLevelXp - status.currentLevelXp, 1);
      percent = Math.max(0, Math.min(100, Math.round(((status.xp - status.currentLevelXp) / span) * 100)));
      params.b = { ui: ' von {p0} bis Stufe {p1}', params: { p0: { number: Number(status.nextLevelXp || 0) }, p1: status.level + 1 } };
    }
    wrap.append(text('div', 'srd-prog-bar-text', '{a}{b}{c}', params));
    const track = element('div', 'srd-prog-bar-track');
    const fill = element('div', 'srd-prog-bar-fill');
    fill.style.width = `${percent}%`;
    track.append(fill);
    track.setAttribute('role', 'img');
    bindAttr(track, 'aria-label', '{a}{b}{c}', params);
    wrap.append(track);
    if (status.canLevelUp) {
      const approved = status.targetLevel > status.level + 1 ? { ui: ' (freigegeben bis Stufe {level})', params: { level: status.targetLevel } } : '';
      wrap.append(text('div', 'srd-prog-ready', 'Bereit für Stufe {p0}{p1}.', { p0: status.level + 1, p1: approved }));
    } else if (status.mode === 'milestone' && status.level < status.maxLevel) {
      wrap.append(text('div', 'srd-prog-hint', 'Der nächste Stufenaufstieg wird von der Spielleitung freigegeben.'));
    }
    return wrap;
  }

  function manageBlock(payload) {
    const status = payload.status;
    const wrap = element('div', 'srd-prog-manage');
    wrap.append(text('div', 'srd-sheet-subtitle', 'Fortschritt verwalten'));

    const mode = element('select', 'srd-prog-select');
    mode.id = 'srdProgMode';
    [['xp', 'Erfahrungspunkte'], ['milestone', 'Meilensteine']].forEach(([value, source]) => mode.append(option(value, source)));
    mode.value = status.mode;
    mode.addEventListener('change', () => save({ mode: mode.value }, { source: 'Modus gespeichert.' }));
    wrap.append(labelled('Stufenaufstieg nach', mode));

    if (status.mode === 'xp') {
      const amount = element('input', 'srd-prog-input');
      amount.type = 'number';
      amount.step = '1';
      amount.id = 'srdProgXpAmount';
      bindAttr(amount, 'placeholder', 'z. B. 300');
      const note = element('input', 'srd-prog-input');
      note.type = 'text';
      note.maxLength = 200;
      note.id = 'srdProgXpNote';
      bindAttr(note, 'placeholder', 'Notiz (optional)');
      const row = element('div', 'srd-prog-row');
      row.append(labelled('EP vergeben (negativ zieht ab)', amount), labelled('Notiz', note));
      row.append(button('EP vergeben', 'srd-prog-btn srd-prog-primary', () => {
        const value = Number(amount.value);
        if (!amount.value || !Number.isInteger(value)) { setStatus(localFailure('Gib eine ganze Zahl ein.'), true); return; }
        save({ addXp: value, note: note.value }, { source: '{sign}{xp} EP gespeichert.', params: { sign: value >= 0 ? '+' : '', xp: { number: value } } });
      }));
      wrap.append(row);
    } else {
      const target = element('select', 'srd-prog-select');
      target.id = 'srdProgTarget';
      for (let level = 1; level <= status.maxLevel; level += 1) target.append(option(level, 'Stufe {p0}', { p0: level }));
      target.value = String(status.milestoneTarget || status.level);
      const row = element('div', 'srd-prog-row');
      row.append(labelled('Freigegeben bis', target));
      row.append(button('Freigabe speichern', 'srd-prog-btn srd-prog-primary', () => save({ milestoneTarget: Number(target.value) }, { source: 'Freigabe gespeichert.' })));
      wrap.append(row);
    }
    return wrap;
  }

  function historyText(entry) {
    const item = entry.label ? String(entry.label) : { ui: 'Gegenstand' };
    switch (entry.type) {
      case 'xp': return ['EP {p0} → {p1}', { p0: { number: Number(entry.from || 0) }, p1: { number: Number(entry.to || 0) } }];
      case 'mode': return [entry.mode === 'xp' ? 'Modus: Erfahrungspunkte' : 'Modus: Meilensteine', {}];
      case 'milestone': return ['Freigabe bis Stufe {p0}', { p0: entry.target ?? '–' }];
      case 'level-down': return ['Stufe {p0} → {p1} (zurückgenommen)', { p0: entry.fromLevel, p1: entry.toLevel }];
      case 'level-up': return ['Stufe {p0} → {p1}{p2}', { p0: entry.fromLevel, p1: entry.toLevel,
        p2: entry.hpGain != null ? { ui: ' ({sign}{hp} TP)', params: { sign: entry.hpGain >= 0 ? '+' : '', hp: entry.hpGain } } : '' }];
      case 'handout': return ['Von der Spielleitung ausgegeben: {p0}', { p0: item }];
      case 'take-back': return ['Von der Spielleitung zurückgenommen: {p0}', { p0: item }];
      default: return null;
    }
  }

  function historyBlock(payload) {
    const entries = (payload.history || []).slice().reverse();
    if (!entries.length) return null;
    const details = element('details', 'srd-prog-history');
    details.append(text('summary', null, 'Verlauf ({p0})', { p0: entries.length }));
    const list = element('ul', 'srd-prog-history-list');
    entries.forEach((entry) => {
      const described = historyText(entry);
      if (!described) return;
      const item = element('li');
      item.append(text('span', null, described[0], described[1]));
      // The note is user text: literal, beside the bound event text.
      if (entry.note) item.append(element('span', 'srd-prog-history-note', ` – ${entry.note}`));
      if (entry.at) item.title = entry.at;
      list.append(item);
    });
    details.append(list);
    return details;
  }

  function levelDownBlock(payload) {
    const last = payload.lastLevel;
    const wrap = element('div', 'srd-prog-down');
    if (!current.confirmDown) {
      const open = button('Letzte Stufe rückgängig machen', 'srd-prog-btn', () => { current.confirmDown = true; render(); });
      open.id = 'srdProgDown';
      wrap.append(open);
      return wrap;
    }
    wrap.append(text('div', 'srd-prog-warn', 'Stufe {p0} ({p1} {p2}) wird zurückgenommen: Trefferpunkte, Wahlen, Zauber und Erfahrung dieser Stufe entfallen. Erfahrungspunkte werden unter die Schwelle der nächsten Stufe gesetzt.',
      { p0: payload.status.level, p1: classRef(last.classKey, last.className), p2: last.classLevel }));
    const row = element('div', 'srd-prog-row');
    const yes = button('Ja, Stufe {level} rückgängig machen', 'srd-prog-btn srd-prog-primary', confirmLevelDown, { level: payload.status.level });
    yes.id = 'srdProgDownConfirm';
    row.append(yes, button('Abbrechen', 'srd-prog-btn', () => { current.confirmDown = false; render(); }));
    wrap.append(row);
    return wrap;
  }

  // The sheet's local lock / explicit view only ever removes actions; the server stays the authority.
  const locked = () => globalThis.SheetLock?.locked === true;

  async function confirmLevelDown() {
    if (locked()) return;
    try {
      const result = await auth.makeAuthRequest(base('/level-down'), 'POST', { expectedLevel: current.payload.status.level });
      current.confirmDown = false;
      current.wizard = null;
      current.payload = result;
      current.notice = { source: 'Stufe {removed} zurückgenommen, der Charakter ist jetzt Stufe {level}.', params: { removed: result.removed.totalLevel, level: result.level } };
      render();
      current.onChange?.({ reload: true, level: result.level, message: current.notice });
    } catch (error) {
      current.confirmDown = false;
      render();
      setStatus(failure(error), true);
    }
  }

  async function save(body, notice) {
    if (locked()) return;
    try {
      current.payload = await auth.makeAuthRequest(base('/progression'), 'PUT', body);
      current.notice = notice;
      current.error = '';
      render();
      current.onChange?.({ reload: false, xp: current.payload.status.xp });
    } catch (error) {
      setStatus(failure(error), true);
    }
  }

  function focusKey() {
    const node = document.activeElement;
    const root = document.getElementById('srdProgression');
    if (!node || !root || !root.contains(node) || node === document.body) return null;
    return { id: node.id, value: node.value, tag: node.tagName, text: node.id ? '' : node.textContent };
  }

  function restoreFocus(key, root) {
    if (!key) return;
    let target = key.id ? document.getElementById(key.id) : null;
    if (!target && key.tag === 'INPUT' && key.value) target = root.querySelector(`input[type="checkbox"][value="${CSS.escape(key.value)}"]`);
    if (!target && key.tag === 'BUTTON' && key.text) target = Array.from(root.querySelectorAll('button')).find((b) => b.textContent === key.text);
    target?.focus({ preventScroll: true });
  }

  function render() {
    const root = document.getElementById('srdProgression');
    if (!root) return;
    const focus = focusKey();
    const payload = current.payload;
    root.replaceChildren();
    root.append(text('div', 'srd-sheet-subtitle', 'Stufe und Erfahrung'));
    const status = element('div', 'srd-prog-status');
    status.id = 'srdProgStatus';
    status.setAttribute('role', 'status');
    status.setAttribute('aria-live', 'polite');
    fillStatus(status, current.notice, false);
    root.append(status);
    root.append(progressBar(payload.status));
    const readOnly = locked();
    if (readOnly) {
      current.wizard = null;
      current.confirmDown = false;
    }
    if (!readOnly && payload.canLevelUp && payload.status.canLevelUp) {
      root.append(button('Stufe {level} aufsteigen', 'srd-prog-btn srd-prog-primary srd-prog-levelup', startWizard, { level: payload.status.level + 1 }));
    }
    if (!readOnly && payload.canLevelDown) root.append(levelDownBlock(payload));
    if (!readOnly && payload.canManage) root.append(manageBlock(payload));
    const history = historyBlock(payload);
    if (history) root.append(history);
    if (current.wizard) root.append(wizardPanel());
    updateClassOptionControls();
    restoreFocus(focus, root);
  }

  // ------------------------------------------------------------------- wizard

  async function startWizard() {
    if (locked()) return;
    const classes = current.evaluation?.classes || [];
    if (!classes.length) return;
    current.wizard = {
      classKey: classes[0].classKey,
      hpMode: 'fixed',
      rolled: '',
      subclass: '',
      advancement: {},
      featureChoices: {},
      expertise: null,
      spells: null,
      multiclassSkills: null,
      result: null,
      error: '',
      busy: false,
    };
    render();
    await refreshPreview(true);
    document.getElementById('srdWizard')?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }

  function closeWizard() {
    current.wizard = null;
    previewToken += 1;
    render();
  }

  function payloadFromWizard() {
    const w = current.wizard;
    const need = w.result?.needs;
    const out = { classKey: w.classKey };
    out.hp = w.hpMode === 'fixed' || w.rolled === '' ? 'fixed' : Number(w.rolled);
    if (need?.subclass && w.subclass) out.subclass = w.subclass;
    if (need?.advancement && w.advancement.kind) {
      const adv = { kind: w.advancement.kind };
      if (adv.kind === 'asi') adv.increases = w.advancement.increases || {};
      if (adv.kind === 'feat') {
        if (w.advancement.featId) adv.featId = w.advancement.featId;
        if (w.advancement.increaseAbility) adv.increaseAbility = w.advancement.increaseAbility;
      }
      out.advancement = adv;
    }
    const choices = {};
    (need?.featureChoices || []).forEach((entry) => {
      const value = w.featureChoices[entry.id];
      if (value !== undefined && value !== '' && !(Array.isArray(value) && !value.length)) choices[entry.id] = value;
    });
    if (Object.keys(choices).length) out.featureChoices = choices;
    if (need?.multiclass?.skillChoices && w.multiclassSkills?.length) out.multiclassSkills = w.multiclassSkills;
    if (need?.expertise && w.expertise) out.expertise = w.expertise;
    if (need?.spells && w.spells) out.spells = w.spells;
    return out;
  }

  function seedFromNeeds(w, need) {
    if (need.multiclass?.skillChoices && w.multiclassSkills === null) w.multiclassSkills = need.multiclass.skillChoices.current.slice();
    if (need.expertise && w.expertise === null) w.expertise = need.expertise.current.slice();
    if (need.spells && w.spells === null) {
      w.spells = {
        cantrips: need.spells.cantrips.current.slice(),
        prepared: need.spells.prepared.current.slice(),
      };
      if (need.spells.spellbook) w.spells.spellbook = need.spells.spellbook.current.slice();
    }
    (need.featureChoices || []).forEach((entry) => {
      if (w.featureChoices[entry.id] === undefined) w.featureChoices[entry.id] = entry.kind === 'option' || entry.kind === 'feat-category' ? '' : (entry.current || []).slice();
    });
  }

  async function refreshPreview(first) {
    const w = current.wizard;
    if (!w) return;
    const token = ++previewToken;
    w.validating = true;
    updateClassOptionControls();
    updateFooter();
    try {
      const result = await auth.makeAuthRequest(base('/level-up/preview'), 'POST', first ? { classKey: w.classKey } : payloadFromWizard());
      if (token !== previewToken || !current.wizard) return;
      w.result = result;
      w.error = '';
      w.validating = false;
      seedFromNeeds(w, result.needs);
      if (first) {
        render();
      } else {
        updateClassOptionControls();
        updateFooter();
      }
    } catch (error) {
      if (token !== previewToken || !current.wizard) return;
      w.error = failure(error);
      // Keep new dependent selections disabled until a successful server check.
      updateFooter();
    }
  }

  function change(mutator, rerender) {
    mutator(current.wizard);
    current.wizard.validating = true;
    if (rerender) render();
    refreshPreview(false);
  }

  function chip(source, params) {
    return text('span', 'srd-prog-chip', source, params);
  }

  function section(source, params) {
    const box = element('div', 'srd-prog-step');
    box.append(text('h4', 'srd-prog-step-title', source, params));
    return box;
  }

  // A rule-text island for a subclass: the rules language's UI words and the entry chosen by identity.
  function preview(id, level, newOnly) {
    const R = rules();
    const ui = R?.literal || globalThis.VTTUi;
    const source = window.SrdRulesDisplay?.entrySource;
    return source ? window.SrdRulePreview.subclass(id, level, newOnly, ui, source) : window.SrdRulePreview.subclass(id, level, newOnly, ui);
  }

  function hpStep(w, need) {
    const box = section('Trefferpunkte');
    box.append(text('p', 'srd-prog-hint', 'W{die} · Konstitutionsmodifikator {modifier}',
      { die: need.hp.die, modifier: `${need.hp.conModifier >= 0 ? '+' : ''}${need.hp.conModifier}` }));
    const group = element('div', 'srd-prog-row');
    group.setAttribute('role', 'group');
    bindAttr(group, 'aria-label', 'Trefferpunkte');
    const fixed = button('Fest: {hp}', 'srd-prog-btn srd-prog-toggle', () => change((x) => { x.hpMode = 'fixed'; }, true), { hp: need.hp.fixed });
    fixed.setAttribute('aria-pressed', String(w.hpMode === 'fixed'));
    const rolled = button('Gewürfelt', 'srd-prog-btn srd-prog-toggle', () => change((x) => { x.hpMode = 'rolled'; }, true));
    rolled.setAttribute('aria-pressed', String(w.hpMode === 'rolled'));
    group.append(fixed, rolled);
    box.append(group);
    if (w.hpMode === 'rolled') {
      const input = element('input', 'srd-prog-input');
      input.type = 'number';
      input.min = '1';
      input.max = String(need.hp.die);
      input.id = 'srdWizRolled';
      input.value = w.rolled;
      input.addEventListener('input', () => { w.rolled = input.value; refreshPreview(false); });
      box.append(labelled('Wurf auf dem W{die} (1 bis {die})', input, { die: need.hp.die }));
    }
    return box;
  }

  function subclassStep(w, need) {
    const box = section('Unterklasse');
    const select = element('select', 'srd-prog-select');
    select.id = 'srdWizSubclass';
    select.append(option('', 'Bitte wählen'));
    need.subclass.options.forEach((id) => select.append(option(id, '{name}', { name: ruleRef(id, subclassName(id)) })));
    select.value = w.subclass;
    select.addEventListener('change', () => change((x) => { x.subclass = select.value; }, true));
    box.append(labelled('Wähle deine Unterklasse', select));
    if (w.subclass) box.append(preview(w.subclass, need.newClassLevel, false));
    return box;
  }

  function advancementStep(w, need) {
    const epic = need.advancement.epicBoon;
    const box = section(epic ? 'Epische Gabe' : 'Attributswerterhöhung oder Talent');
    const adv = w.advancement;
    const group = element('div', 'srd-prog-row');
    group.setAttribute('role', 'group');
    bindAttr(group, 'aria-label', 'Art der Verbesserung');
    const asi = button('Attributswerterhöhung', 'srd-prog-btn srd-prog-toggle', () => change((x) => { x.advancement = { kind: 'asi', mode: 'two', increases: {} }; }, true));
    asi.setAttribute('aria-pressed', String(adv.kind === 'asi'));
    const feat = button(epic ? 'Epische Gabe' : 'Talent', 'srd-prog-btn srd-prog-toggle', () => change((x) => { x.advancement = { kind: 'feat' }; }, true));
    feat.setAttribute('aria-pressed', String(adv.kind === 'feat'));
    group.append(asi, feat);
    box.append(group);

    const abilityOptions = (allowed, selected, onPick, source, params, id) => {
      const select = element('select', 'srd-prog-select');
      select.id = id;
      select.append(option('', 'Bitte wählen'));
      allowed.forEach((key) => select.append(option(key, '{name}', { name: abilityRef(key) })));
      select.value = selected || '';
      select.addEventListener('change', () => onPick(select.value));
      return labelled(source, select, params);
    };

    if (adv.kind === 'asi') {
      const mode = adv.mode || 'two';
      const modes = element('div', 'srd-prog-row');
      const two = button('+2 auf ein Attribut', 'srd-prog-btn srd-prog-toggle', () => change((x) => { x.advancement = { kind: 'asi', mode: 'two', increases: {} }; }, true));
      two.setAttribute('aria-pressed', String(mode === 'two'));
      const ones = button('+1 auf zwei Attribute', 'srd-prog-btn srd-prog-toggle', () => change((x) => { x.advancement = { kind: 'asi', mode: 'ones', increases: {} }; }, true));
      ones.setAttribute('aria-pressed', String(mode === 'ones'));
      modes.append(two, ones);
      box.append(modes);
      const increases = adv.increases || {};
      if (mode === 'two') {
        const picked = Object.keys(increases)[0];
        box.append(abilityOptions(ABILITIES, picked, (value) => change((x) => { x.advancement.increases = value ? { [value]: 2 } : {}; }, false), '+2 auf', {}, 'srdWizAsiA'));
      } else {
        const picked = Object.keys(increases);
        [0, 1].forEach((n) => {
          const allowed = ABILITIES.filter((key) => key === picked[n] || !picked.includes(key));
          box.append(abilityOptions(allowed, picked[n], (value) => change((x) => {
            const next = picked.slice();
            if (value) next[n] = value; else next.splice(n, 1);
            x.advancement.increases = Object.fromEntries(next.filter(Boolean).map((key) => [key, 1]));
          }, true), '+1 auf ({p0})', { p0: n + 1 }, `srdWizAsiO${n}`));
        });
      }
    } else if (adv.kind === 'feat') {
      const category = epic ? 'Epische-Gabe-Talent' : 'Allgemeines Talent';
      const feats = srdCreatorData.feats.filter((f) => f.category === category && f.id !== 'feats.descriptions.ability-score-improvement');
      const select = element('select', 'srd-prog-select');
      select.id = 'srdWizFeat';
      select.append(option('', 'Bitte wählen'));
      feats.forEach((f) => {
        // The prerequisite is canonical data of unproven language: literal, never translated.
        const prerequisite = f.prerequisite?.raw;
        select.append(prerequisite
          ? option(f.id, '{name} ({prerequisite})', { name: ruleRef(f.id, f.name), prerequisite: String(prerequisite) })
          : option(f.id, '{name}', { name: ruleRef(f.id, f.name) }));
      });
      select.value = adv.featId || '';
      select.addEventListener('change', () => change((x) => { x.advancement.featId = select.value || undefined; delete x.advancement.increaseAbility; }, true));
      box.append(labelled('Talent', select));
      const chosen = srdCreatorData.feats.find((f) => f.id === adv.featId);
      if (chosen?.abilityIncrease) {
        const allowed = chosen.abilityIncrease.abilities === 'any' ? ABILITIES : chosen.abilityIncrease.abilities;
        box.append(abilityOptions(allowed, adv.increaseAbility, (value) => change((x) => { x.advancement.increaseAbility = value || undefined; }, false),
          '{p0}: {p1}', { p0: ruleRef(chosen.id, chosen.name), p1: { ui: '+1 auf' } }, 'srdWizFeatAbility'));
      }
    }
    return box;
  }

  // entry: {id, name (canonical text, search only), ref (display parameter), sub (parameter, literal or
  // null), classOption, level}. Display names are bound references; nothing is matched by display text.
  function checklist(options, picked, limit, onChange, locked) {
    const wrap = element('div', 'srd-prog-checks');
    options.forEach((entry) => {
      const row = element('label', 'srd-prog-check');
      const box = element('input');
      box.type = 'checkbox';
      box.value = entry.id;
      box.checked = picked.includes(entry.id);
      const isLocked = locked?.includes(entry.id);
      box.disabled = Boolean(isLocked) || (!box.checked && limit != null && picked.length >= limit);
      if (entry.classOption) {
        row.dataset.classOption = entry.id;
        row.dataset.optionBaseText = typeof entry.sub === 'string' ? entry.sub : '';
        row.dataset.optionLimit = String(limit);
        row.dataset.optionLocked = String(Boolean(isLocked));
      }
      box.addEventListener('change', () => {
        const next = box.checked ? picked.concat(entry.id) : picked.filter((id) => id !== entry.id);
        onChange(next);
      });
      const name = text('span', null, '{name}', { name: entry.ref ?? String(entry.name ?? '') });
      name.dataset.progName = '';
      row.append(box, name);
      if (entry.classOption) row.append(element('small', null, typeof entry.sub === 'string' ? entry.sub : ''));
      else if (entry.sub) row.append(fillJoined(element('small'), [entry.sub]));
      const subText = typeof entry.sub === 'string' ? entry.sub : entry.subText || '';
      row.dataset.search = `${entry.name ?? ''} ${subText}`.toLowerCase();
      if (entry.level != null) row.dataset.level = String(entry.level);
      wrap.append(row);
    });
    return wrap;
  }

  function updateClassOptionControls() {
    const w = current?.wizard;
    if (!w) return;
    const verdicts = w.result?.evaluation?.classOptionEligibility?.[w.classKey] || {};
    document.querySelectorAll('[data-class-option]').forEach((row) => {
      const box = row.querySelector('input');
      const verdict = verdicts[row.dataset.classOption];
      const picked = row.parentElement.querySelectorAll('input:checked').length;
      // Previously invalid choices must remain removable for an explicit repair.
      const locked = row.dataset.optionLocked === 'true' && verdict?.eligible;
      box.disabled = Boolean(locked) || (!box.checked && (w.validating || !verdict?.eligible || picked >= Number(row.dataset.optionLimit)));
      // Server reasons stay literal; only the authored "checking" status is bound.
      fillJoined(row.querySelector('small'), [row.dataset.optionBaseText,
        w.validating ? { ui: 'Voraussetzungen werden geprüft …' } : (verdict?.reasons || []).join(' ')]);
    });
  }

  function counter(have, need) {
    const node = text('div', `srd-prog-counter${have === need ? ' is-done' : ''}`, '{p0} von {p1} gewählt', { p0: have, p1: need });
    node.setAttribute('aria-live', 'polite');
    return node;
  }

  const shownName = (row) => row.querySelector('[data-prog-name]')?.textContent || '';

  function filterable(list, spells = false) {
    const wrap = element('div', 'srd-prog-filterable');
    if (spells) {
      const sort = element('select', 'srd-prog-select');
      [['level', 'Grad, dann Name'], ['name', 'Name']].forEach(([value, source]) => sort.append(option(value, source)));
      // Collation of the rules language at the time of sorting; a language switch itself never re-sorts.
      const reorder = () => {
        const locale = rulesLocale();
        [...list.children].sort((a, b) => (sort.value === 'level' ? Number(a.dataset.level) - Number(b.dataset.level) : 0)
          || shownName(a).localeCompare(shownName(b), locale)).forEach((row) => list.append(row));
      };
      sort.value = current.wizard.spellSort || 'level';
      sort.addEventListener('change', () => { current.wizard.spellSort = sort.value; reorder(); });
      reorder();
      wrap.append(labelled('Zaubersortierung', sort));
    }
    if (list.children.length > 12) {
      const search = element('input', 'srd-prog-input');
      search.type = 'search';
      bindAttr(search, 'placeholder', 'Suchen');
      bindAttr(search, 'aria-label', 'Liste durchsuchen');
      // Matches the displayed (rules-language) or the canonical name.
      search.addEventListener('input', () => {
        const locale = rulesLocale();
        const needle = search.value.trim().toLocaleLowerCase(locale);
        list.querySelectorAll('.srd-prog-check').forEach((row) => {
          row.hidden = Boolean(needle) && !row.dataset.search.includes(needle) && !row.textContent.toLocaleLowerCase(locale).includes(needle);
        });
      });
      wrap.append(search);
    }
    wrap.append(list);
    return wrap;
  }

  function weaponAllowed(entry, weapon) {
    return entry.weaponProficiencies.some((g) => g.category === weapon.category && (!g.requiresProperty || weapon.properties.some((p) => g.requiresProperty.includes(p.name))));
  }

  function featureChoiceStep(w, need, pending) {
    const entry = classEntry(w.classKey);
    const definition = entry.featureChoices.find((c) => c.id === pending.id);
    const box = definition
      ? section('{p0} ({p1})', { p0: choiceRef(pending.id), p1: classRef(w.classKey, entry.name) })
      : section('{p0}', { p0: choiceRef(pending.id) });
    const value = w.featureChoices[pending.id];
    if (pending.kind === 'option') {
      const row = element('div', 'srd-prog-row');
      Object.keys(definition.options).forEach((id) => {
        const pick = button('{p0}', 'srd-prog-btn srd-prog-toggle', () => change((x) => { x.featureChoices[pending.id] = id; }, true), { p0: optionRef(id) });
        pick.setAttribute('aria-pressed', String(value === id));
        row.append(pick);
      });
      box.append(row);
      return box;
    }
    if (pending.kind === 'feat-category') {
      const select = element('select', 'srd-prog-select');
      select.id = `srdWizChoice-${pending.id}`;
      select.append(option('', 'Bitte wählen'));
      srdCreatorData.feats.filter((f) => f.category.startsWith(definition.category))
        .forEach((f) => select.append(option(f.id, '{name}', { name: ruleRef(f.id, f.name) })));
      select.value = value || '';
      select.addEventListener('change', () => change((x) => { x.featureChoices[pending.id] = select.value; }, false));
      // The category is canonical data without a pinned term: literal.
      box.append(labelled('{p0}', select, { p0: String(definition.category ?? '') }));
      return box;
    }
    let options = [];
    const classLevel = need.newClassLevel;
    if (pending.kind === 'weapon-mastery') {
      options = srdCreatorData.equipment.weapons
        .filter((wp) => weaponAllowed(entry, wp) && (!/-melee$/.test(definition.weapons || '') || wp.kind === 'melee'))
        .map((wp) => ({ id: wp.id, name: wp.name, ref: ruleRef(wp.id, wp.name),
          sub: wp.mastery ? { term: ['weaponMasteries', wp.mastery], fallback: wp.mastery } : null, subText: wp.mastery || '' }));
    } else if (pending.kind === 'class-option') {
      options = srdCreatorData.classOptions
        .filter((o) => o.classKey === w.classKey && o.kind === definition.optionKind && (o.minClassLevel || 1) <= classLevel)
        .map((o) => ({ id: o.id, name: o.name, ref: ruleRef(o.id, o.name), sub: [o.prerequisite, o.cost].filter(Boolean).join(' · ') || null, classOption: true }));
    } else if (pending.kind === 'language') {
      options = srdCreatorData.languages.filter((l) => !l.automatic)
        .map((l) => ({ id: l.id, name: l.name, ref: { term: ['languages', l.id], fallback: l.name } }));
    }
    const elsewhere = Object.entries(w.featureChoices)
      .filter(([id, v]) => id !== pending.id && Array.isArray(v))
      .flatMap(([, v]) => v);
    const locked = need.featureChoices.find((c) => c.id === pending.id)?.current || [];
    options = options.filter((o) => !elsewhere.includes(o.id));
    const picked = Array.isArray(value) ? value : [];
    box.append(counter(picked.length, pending.need));
    box.append(text('p', 'srd-prog-hint', 'Bereits gewählte Einträge bleiben erhalten; wähle zusätzlich die fehlenden.'));
    box.append(filterable(checklist(options, picked, pending.need, (next) => change((x) => { x.featureChoices[pending.id] = next; }, true), locked)));
    return box;
  }

  const skillEntry = (id, fallback) => ({ id, name: fallback, ref: { term: ['skills', id], fallback: String(fallback ?? id) } });

  function multiclassStep(w, need) {
    const info = need.multiclass;
    const box = section('Mehrklassigkeit: {p0}', { p0: classRef(need.classKey || w.classKey, need.className) });
    // Server text of unproven language: literal.
    if (info.grants.source) box.append(element('p', 'srd-prog-hint', info.grants.source));
    if (info.skillChoices) {
      const options = info.skillChoices.options
        ? info.skillChoices.options.map((id) => skillEntry(id, current.evaluation?.skills?.[id]?.name || srdCreatorData.skills.find((s) => s.id === id)?.name || id))
        : srdCreatorData.skills.map((s) => skillEntry(s.id, s.name));
      const picked = w.multiclassSkills || [];
      box.append(text('h5', 'srd-prog-sub', 'Fertigkeit'), counter(picked.length, info.skillChoices.count));
      box.append(checklist(options, picked, info.skillChoices.count, (next) => change((x) => { x.multiclassSkills = next; }, true)));
    }
    return box;
  }

  function expertiseStep(w, need) {
    const box = section('Expertise');
    const skills = current.evaluation?.skills || {};
    const gained = w.multiclassSkills || [];
    const pool = Object.entries(skills)
      .filter(([id, row]) => row.proficiency === 'proficient' || row.proficiency === 'expertise' || gained.includes(id))
      .map(([id, row]) => skillEntry(id, row.name));
    const picked = w.expertise || [];
    const total = need.expertise.current.length + need.expertise.add;
    box.append(counter(picked.length, total));
    box.append(checklist(pool, picked, total, (next) => change((x) => { x.expertise = next; }, true), need.expertise.current));
    return box;
  }

  function spellsStep(w, need) {
    const box = section('{className}: Zauber', { className: classRef(w.classKey, need.className) });
    const spells = need.spells;
    const lists = srdCreatorData.spellLists[w.classKey] || [];
    const meta = srdCreatorData.spells;
    const entryOf = (id) => ({ id, level: meta[id].level, name: meta[id].name, ref: ruleRef(id, meta[id].name),
      sub: meta[id].level === 0 ? { ui: 'Zaubertrick' } : { ui: 'Grad {level}', params: { level: meta[id].level } } });
    const cantrips = lists.filter((id) => meta[id].level === 0).map(entryOf);
    const leveled = lists.filter((id) => meta[id].level >= 1 && meta[id].level <= spells.maxGrade).map(entryOf);
    const set = (field, next) => change((x) => { x.spells[field] = next; }, true);

    if (spells.cantrips.count) {
      box.append(text('h5', 'srd-prog-sub', 'Zaubertricks'), counter(w.spells.cantrips.length, spells.cantrips.count));
      box.append(filterable(checklist(cantrips, w.spells.cantrips, spells.cantrips.count, (next) => set('cantrips', next)), true));
    }
    if (spells.spellbook) {
      box.append(text('h5', 'srd-prog-sub', 'Zauberbuch'), counter(w.spells.spellbook.length, spells.spellbook.count));
      box.append(text('p', 'srd-prog-hint', 'Zauber im Zauberbuch bleiben erhalten.'));
      box.append(filterable(checklist(leveled, w.spells.spellbook, spells.spellbook.count, (next) => change((x) => {
        x.spells.spellbook = next;
        x.spells.prepared = x.spells.prepared.filter((id) => next.includes(id));
      }, true), spells.spellbook.current), true));
    }
    if (spells.prepared.count) {
      const pool = spells.spellbook ? leveled.filter((entry) => w.spells.spellbook.includes(entry.id)) : leveled;
      box.append(text('h5', 'srd-prog-sub', spells.spellbook ? 'Vorbereitete Zauber (aus dem Zauberbuch)' : 'Vorbereitete Zauber'), counter(w.spells.prepared.length, spells.prepared.count));
      box.append(filterable(checklist(pool, w.spells.prepared, spells.prepared.count, (next) => set('prepared', next)), true));
    }
    return box;
  }

  function wizardPanel() {
    const w = current.wizard;
    const panel = element('div', 'srd-prog-wizard');
    panel.id = 'srdWizard';
    panel.setAttribute('role', 'region');
    bindAttr(panel, 'aria-label', 'Stufenaufstieg');
    const need = w.result?.needs;
    if (!need) {
      const hint = element('p', 'srd-prog-hint');
      if (w.error) hint.append(contentNode(w.error));
      else bindLeaf(hint, 'Lade Stufenaufstieg…');
      panel.append(hint);
      if (w.error) panel.append(button('Schließen', 'srd-prog-btn', closeWizard));
      return panel;
    }
    const head = element('div', 'srd-prog-wizard-head');
    head.append(text('h3', 'srd-prog-wizard-title', 'Stufe {p0}: {p1} {p2}',
      { p0: need.newTotalLevel, p1: classRef(need.classKey || w.classKey, need.className), p2: need.newClassLevel }));
    head.append(chip('Übungsbonus +{bonus}', { bonus: need.proficiencyBonus }));
    panel.append(head);

    const options = current.payload.multiclassOptions || [];
    if (options.filter((o) => o.eligible).length > 1) {
      const select = element('select', 'srd-prog-select');
      select.id = 'srdWizClass';
      options.forEach((c) => {
        const name = classRef(c.classKey, c.name);
        const node = c.owned
          ? option(c.classKey, '{p0} {p1}', { p0: name, p1: c.level })
          : option(c.classKey, '{p0} (neue Klasse){p1}', { p0: name, p1: c.eligible ? '' : { ui: ' – nicht verfügbar' } });
        node.disabled = !c.eligible;
        if (c.reason) node.title = c.reason; // server text: literal
        select.append(node);
      });
      select.value = w.classKey;
      select.addEventListener('change', () => {
        current.wizard = { ...w, classKey: select.value, subclass: '', advancement: {}, featureChoices: {}, expertise: null, spells: null, multiclassSkills: null, result: null };
        render();
        refreshPreview(true);
      });
      panel.append(labelled('Klasse', select));
      const blocked = options.filter((o) => !o.eligible);
      if (blocked.length) {
        const details = element('details', 'srd-prog-history');
        details.append(text('summary', null, 'Nicht verfügbare Klassen ({p0})', { p0: blocked.length }));
        const list = element('ul', 'srd-prog-history-list');
        blocked.forEach((o) => list.append(multiclassReasonNode(o)));
        details.append(list);
        panel.append(details);
      }
    }

    if (need.features.length) {
      const features = element('div', 'srd-prog-features');
      features.append(text('span', 'srd-prog-field-label', 'Neue Merkmale'));
      need.features.forEach((f) => features.append(chip('{name}', { name: ruleRef(f.id, f.name) })));
      panel.append(features);
    }

    panel.append(hpStep(w, need));
    if (need.multiclass) panel.append(multiclassStep(w, need));
    if (need.subclass) panel.append(subclassStep(w, need));
    else if (need.subclassId) panel.append(preview(need.subclassId, need.newClassLevel, true));
    if (need.advancement) panel.append(advancementStep(w, need));
    need.featureChoices.forEach((pending) => panel.append(featureChoiceStep(w, need, pending)));
    if (need.expertise && w.expertise) panel.append(expertiseStep(w, need));
    if (need.spells && w.spells) panel.append(spellsStep(w, need));

    const footer = element('div', 'srd-prog-footer');
    footer.id = 'srdWizFooter';
    panel.append(footer);
    queueMicrotask(updateFooter);
    return panel;
  }

  function updateFooter() {
    const footer = document.getElementById('srdWizFooter');
    const w = current?.wizard;
    if (!footer || !w) return;
    footer.replaceChildren();
    if (w.error) {
      const warn = element('div', 'srd-prog-warn is-error');
      warn.append(contentNode(w.error));
      footer.append(warn);
    }
    const result = w.result;
    let ready = false;
    if (result) {
      const blockers = result.blockers || [];
      // Server blockers: code-keyed lead (English rules) plus the exact message (S5).
      blockers.forEach((b) => footer.append(blockerNode(b)));
      const gain = result.hpGain;
      footer.append(text('div', 'srd-prog-summary', 'Trefferpunkte: {p0} ({p1}{p2}) · Übungsbonus +{p3} · Rüstungsklasse {p4}',
        { p0: result.evaluation.hitPoints.max, p1: gain >= 0 ? '+' : '', p2: gain, p3: result.evaluation.proficiencyBonus, p4: result.evaluation.armorClass.value }));
      ready = !blockers.length && !w.error && !w.validating && (w.hpMode === 'fixed' || Number(w.rolled) >= 1) && !w.busy;
    }
    const confirm = w.busy
      ? button('Speichere…', 'srd-prog-btn srd-prog-primary', confirmLevelUp)
      : button('Stufe {level} bestätigen', 'srd-prog-btn srd-prog-primary', confirmLevelUp, { level: result?.needs?.newTotalLevel ?? '' });
    confirm.id = 'srdWizConfirm';
    confirm.disabled = !ready;
    footer.append(confirm, button('Abbrechen', 'srd-prog-btn', closeWizard));
  }

  async function confirmLevelUp() {
    const w = current.wizard;
    if (!w?.result || w.validating || locked()) return;
    w.busy = true;
    updateFooter();
    try {
      const body = { ...payloadFromWizard(), expectedLevel: current.payload.status.level };
      const result = await auth.makeAuthRequest(base('/level-up'), 'POST', body);
      current.wizard = null;
      current.payload = result;
      current.notice = { source: 'Aufgestiegen auf Stufe {level} ({sign}{hp} Trefferpunkte).', params: { level: result.level, sign: result.hpGain >= 0 ? '+' : '', hp: result.hpGain } };
      render();
      current.onChange?.({ reload: true, level: result.level, message: current.notice });
    } catch (error) {
      w.busy = false;
      w.error = failure(error);
      updateFooter();
    }
  }

  // ------------------------------------------- rules-language switch: preview islands
  // Bound leaves follow the switch through VTTI18n.module().refresh(). Preview islands hold fetched rule
  // text, so each is rebuilt off-DOM with the new entry source and swapped in place. Latest switch wins;
  // stale or failed rebuilds are discarded; a focused island waits until focus has left it.

  let switchSeq = 0;
  let switchLocale = rulesLocale();
  const pendingSwaps = new WeakMap(); // island -> {replacement, seq, locale}
  const watchedIslands = new WeakSet();

  const isCurrent = (seq, locale) => seq === switchSeq && locale === rulesLocale();

  function copyOpenState(from, to) {
    const byLevel = (root) => {
      const map = new Map();
      root.querySelectorAll('details[data-feature-level]').forEach((node) => {
        const key = node.dataset.featureLevel;
        if (!map.has(key)) map.set(key, []);
        map.get(key).push(node);
      });
      return map;
    };
    const before = byLevel(from);
    byLevel(to).forEach((list, level) => list.forEach((node, index) => {
      const previous = before.get(level)?.[index];
      if (previous) node.open = previous.open;
    }));
    const laterBefore = from.querySelector('details[data-feature-later]');
    const laterAfter = to.querySelector('details[data-feature-later]');
    if (laterBefore && laterAfter) laterAfter.open = laterBefore.open;
  }

  function dropPending(island) {
    pendingSwaps.delete(island);
    if (island.dataset) delete island.dataset.rulesPreviewPending;
  }

  function swapIsland(island, replacement) {
    dropPending(island);
    copyOpenState(island, replacement);
    const replace = () => island.replaceWith(replacement);
    const scroll = window.SheetRulesScroll;
    if (scroll?.state?.() === 'open') { replace(); scroll.restore(); } // restore point of the open window
    else if (scroll?.preserve) scroll.preserve(replace); // its own record around a later swap
    else replace();
  }

  function settlePending(island) {
    const job = pendingSwaps.get(island);
    if (!job) return;
    if (!isCurrent(job.seq, job.locale) || !island.isConnected) { dropPending(island); return; }
    if (island.contains(document.activeElement)) return; // still focused: keep waiting
    swapIsland(island, job.replacement);
  }

  function deferSwap(island, replacement, seq, locale) {
    pendingSwaps.set(island, { replacement, seq, locale }); // one pending replacement; the latest wins
    island.dataset.rulesPreviewPending = '';
    if (watchedIslands.has(island)) return;
    watchedIslands.add(island);
    island.addEventListener('focusout', (event) => {
      if (event.relatedTarget && island.contains(event.relatedTarget)) return; // moved inside the island
      // Wait until focus has settled, then re-check connection, focus, locale and sequence.
      window.setTimeout(() => window.requestAnimationFrame(() => settlePending(island)), 0);
    });
  }

  function rebuildIsland(island, seq, locale) {
    const id = island.dataset.subclassPreview;
    const level = Number(island.dataset.subclassLevel);
    if (!id || !Number.isFinite(level)) return;
    const replacement = preview(id, level, island.dataset.newOnly === 'true');
    Promise.resolve(replacement.srdReady).then((ok) => {
      if (ok === false) return; // a failed rebuild never replaces a working island
      if (!isCurrent(seq, locale) || !island.isConnected) return;
      if (island.contains(document.activeElement)) { deferSwap(island, replacement, seq, locale); return; }
      swapIsland(island, replacement);
    }).catch((error) => console.error(error));
  }

  async function refreshIslands(seq, locale) {
    const adapter = window.SrdRulesDisplay;
    // The sheet's own listener has started the overlay GET; join it (deduplicated per version) only
    // while it is still loading, so the entry source reflects the final state.
    for (let attempt = 0; attempt < 3 && adapter && locale === 'en' && adapter.state() === 'loading'; attempt += 1) {
      try { await adapter.load(); } catch (error) { break; }
      if (!isCurrent(seq, locale)) return;
    }
    if (!isCurrent(seq, locale) || !window.SrdRulePreview) return;
    const root = document.getElementById('srdProgression');
    if (!root) return;
    root.querySelectorAll('[data-subclass-preview]').forEach((island) => rebuildIsland(island, seq, locale));
  }

  window.addEventListener('vtt:displaychange', () => {
    const locale = rulesLocale();
    if (locale === switchLocale) return; // theme/unit change: nothing to rebuild
    switchLocale = locale;
    const seq = ++switchSeq;
    // After the sheet's own displaychange handling (registered later) has run.
    window.setTimeout(() => { refreshIslands(seq, locale).catch((error) => console.error(error)); }, 0);
  });

  /* Loads level/XP into #srdProgression; `onChange({reload})` lets the sheet refresh after the level changed. */
  /* Redraws from the loaded payload after the sheet's lock changed; nothing is fetched or saved. */
  window.renderSrdProgression = () => { if (current?.payload) render(); };

  window.loadSrdProgression = async function (character, evaluation, onChange) {
    const root = document.getElementById('srdProgression');
    if (!root) return;
    try {
      const payload = await auth.makeAuthRequest(`/api/srd-creator/characters/${character.id}/progression`);
      current = { character, evaluation, payload, onChange, notice: '', wizard: null };
      render();
    } catch (error) {
      root.replaceChildren(text('div', 'sheet-empty', 'Stufe und Erfahrung konnten nicht geladen werden.'));
    }
  };
})();
