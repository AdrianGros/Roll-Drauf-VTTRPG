globalThis.VTTUi ||= (source,parameters={}) => globalThis.VTTI18n?.literal(source,parameters) ?? source.replace(/\{([a-zA-Z0-9_]+)\}/g,(m,k)=>Object.prototype.hasOwnProperty.call(parameters,k)?String(parameters[k]):m);
globalThis.VTTUiHTML ||= source => globalThis.VTTUi(source).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
/* Browser-local presentation. Only repository-authored, explicitly marked UI is translated. */
(function(){
  'use strict';
  const KEY='vtt.display.v1';
  // contentLanguage (W01/K34) is additive: 'auto' follows the UI language, an explicit
  // edition only applies where that edition actually exists. Older stored values lack it.
  const defaults=Object.freeze({schema:1,theme:'paper',language:'de',unit:'m',accent:'default',stickyPortrait:false,contentLanguage:'auto'});
  const own=(obj,key)=>Object.prototype.hasOwnProperty.call(obj,key);
  function clean(raw){
    raw=raw && typeof raw==='object' && !Array.isArray(raw)?raw:{};
    return {schema:1,theme:['paper','night'].includes(raw.theme)?raw.theme:'paper',language:['de','en'].includes(raw.language)?raw.language:'de',
      unit:['m','ft'].includes(raw.unit)?raw.unit:'m',accent:['default','bronze','teal'].includes(raw.accent)?raw.accent:'default',stickyPortrait:raw.stickyPortrait===true,
      contentLanguage:['auto','de','en'].includes(raw.contentLanguage)?raw.contentLanguage:'auto'};
  }
  // Shared review-web roles (menus, dialogs, focus, navigation group) load on every page that
  // loads the display preferences, without editing each page template.
  (function sharedStyles(){
    try{
      if(document.querySelector('link[data-review-web]'))return;
      const link=document.createElement('link');link.rel='stylesheet';
      link.href=new URL('../css/review-web.css',document.currentScript?.src || location.origin+'/static/js/display-preferences.js').href;
      link.dataset.reviewWeb='';
      (document.head || document.documentElement).appendChild(link);
    }catch(_){/* presentation only */}
  })();
  let prefs;
  try{const raw=localStorage.getItem(KEY);prefs=clean(raw?JSON.parse(raw):JSON.parse(localStorage.getItem('vtt.sheet.display.v1') || '{}'));}catch(_){prefs={...defaults};}
  const language=prefs.language; // A language change takes effect on the explicitly requested reload.
  const messages=window.VTTUiMessages || {};
  const bySource=new Map(Object.entries(messages).filter(([,row])=>row.source).map(([key,row])=>[row.source,key]));
  function localized(key,parameters={},locale=language){
    const row=messages[key];let result=row?(row[locale] || row.de):key;
    return String(result).replace(/\{([a-zA-Z0-9_]+)\}/g,(match,name)=>own(parameters,name)?String(parameters[name]):match);
  }
  const t=(key,parameters={})=>localized(key,parameters,language);
  function literal(source,parameters={}){const key=bySource.get(source);return key?t(key,parameters):String(source).replace(/\{([a-zA-Z0-9_]+)\}/g,(m,name)=>own(parameters,name)?String(parameters[name]):m);}
  // The nearest scope marker decides: a site opt-out nested in a module keeps the site language;
  // a node with neither marker (for example the creator's site navigation) stays site language.
  function inRulesScope(node){
    const scope=node.closest?.('[data-rules-locale-scope],[data-site-locale-scope]');
    return !!scope && scope.hasAttribute('data-rules-locale-scope');
  }
  function translate(root=document,rules=false){
    const nodes=[];if(root.nodeType===1)nodes.push(root);
    if(root.querySelectorAll)nodes.push(...root.querySelectorAll('[data-ui-key],[data-ui-title],[data-ui-placeholder],[data-ui-aria-label],[data-ui-alt]'));
    for(const node of nodes){
      if(inRulesScope(node)!==rules)continue;
      const t=(key,parameters={})=>localized(key,parameters,rules?contentLocale():language);
      if(node.dataset.uiKey && messages[node.dataset.uiKey]){const value=t(node.dataset.uiKey);if(node.textContent!==value)node.textContent=value;}
      for(const attribute of ['title','placeholder','aria-label','alt']){
        const key=node.getAttribute('data-ui-'+attribute);if(key && messages[key])node.setAttribute(attribute,t(key));
      }
    }
  }
  /* FV01 module bindings (additive). Persistent module text stores its authored source plus typed
     parameters per element slot and is re-resolved in place when the rules locale changes. Only the
     `source` argument and {ui} parameters are catalog-resolved; every other value is literal or a
     canonical reference answered by the registered resolver. Nodes, values, focus, caret and files
     are never replaced; a slot is rewritten only when its signature [text, lang, parts] changes. */
  const BOUND='data-rules-bound';
  const BOUND_ATTRIBUTES=Object.freeze(['title','placeholder','aria-label','alt']);
  const LABEL_TAGS=new Set(['span','div','p','small','strong','em','b','i','bdi','li','dt','dd','td','th','caption','figcaption','legend','h1','h2','h3','h4','h5','h6']);
  const bindings=new WeakMap(); // Element -> Map<slot, descriptor>; released together with the element.
  const ownedParts=new WeakSet(); // <bdi> parts created by label slots; anything else is never removed.
  let ruleResolver=null;
  const isRecord=value=>!!value && typeof value==='object' && !Array.isArray(value);
  const partLang=value=>value==='de' || value==='en'?value:null;
  function formatNumber(value,max,locale){
    const number=Number(value);if(!Number.isFinite(number))return String(value);
    const digits=Number.isInteger(max) && max>=0 && max<=20?max:2;
    return new Intl.NumberFormat(locale==='en'?'en-US':'de-DE',{maximumFractionDigits:digits}).format(number);
  }
  // Same code choice as the server's cost_text: GM when divisible by 100, SM by 10, else KM.
  function localPrice(value,locale){
    const cp=Number(value);if(!Number.isSafeInteger(cp) || cp<=0)return {text:'',lang:null};
    const [code,unit]=cp%100===0?['GM',100]:cp%10===0?['SM',10]:['KM',1];
    return {text:formatNumber(cp/unit,2,locale)+' '+code,lang:null};
  }
  function reference(value,locale){
    let result=null;
    if(ruleResolver){try{result=ruleResolver(value);}catch(error){console.error(error);}}
    if(isRecord(result) && typeof result.text==='string')return {text:result.text,lang:partLang(result.lang)};
    if(own(value,'price'))return localPrice(value.price,locale);
    return {text:value.fallback===undefined || value.fallback===null?'':String(value.fallback),lang:null};
  }
  function compose(source,parameters,locale,depth){
    const key=bySource.get(source),row=key?messages[key]:null;
    const template=String(row?(row[locale] || row.de):source);
    const parts=[];
    const authored=text=>{
      if(!text)return;const previous=parts[parts.length-1];
      if(previous && previous.kind==='text')previous.text+=text;else parts.push({kind:'text',text,lang:null});
    };
    let last=0;
    for(const match of template.matchAll(/\{([a-zA-Z0-9_]+)\}/g)){
      authored(template.slice(last,match.index));last=match.index+match[0].length;
      if(!isRecord(parameters) || !own(parameters,match[1])){authored(match[0]);continue;}
      const value=parameters[match[1]];
      if(value===null || value===undefined)continue;
      if(['string','number','boolean'].includes(typeof value)){parts.push({kind:'value',text:String(value),lang:null});continue;}
      if(!isRecord(value)){console.error('VTTI18n.module: unsupported parameter',match[1]);continue;}
      if(own(value,'ui')){
        if(depth>=8){console.error('VTTI18n.module: nested label too deep',match[1]);continue;}
        for(const part of compose(String(value.ui),value.params,locale,depth+1)){if(part.kind==='text')authored(part.text);else parts.push(part);}
      }else if(own(value,'de'))parts.push({kind:'value',text:String(value.de),lang:locale==='en'?'de':null});
      else if(own(value,'number'))parts.push({kind:'value',text:formatNumber(value.number,value.max,locale),lang:null});
      else if(['rule','term','abbr','price'].some(name=>own(value,name)))parts.push({kind:'value',...reference(value,locale)});
      else console.error('VTTI18n.module: unsupported parameter',match[1]);
    }
    authored(template.slice(last));
    return parts;
  }
  function resolveSlot(descriptor){
    const parts=compose(descriptor.source,descriptor.params,contentLocale(),0);
    const text=parts.map(part=>part.text).join('');
    const single=parts.length===1 && parts[0].kind==='value';
    const lang=single?parts[0].lang:null;
    return {text,lang,single,parts,signature:JSON.stringify([text,lang,parts.map(part=>[part.kind,part.text,part.lang])])};
  }
  function writeSlot(element,slot,descriptor){
    const value=resolveSlot(descriptor);
    if(value.signature===descriptor.signature)return;
    if(descriptor.mode==='attr'){
      const attribute=slot.slice(5);
      if(element.getAttribute(attribute)!==value.text)element.setAttribute(attribute,value.text);
    }else if(descriptor.mode==='leaf'){
      if(element.firstElementChild){console.warn('VTTI18n.module: bound text element has element children; left unchanged',element);return;}
      const nodes=element.childNodes;
      if(nodes.length===1 && nodes[0].nodeType===3){if(nodes[0].data!==value.text)nodes[0].data=value.text;}
      else if(element.textContent!==value.text)element.textContent=value.text;
      // Only a slot whose whole template is one reference may claim a language for the element.
      if(value.single){
        if(value.lang){if(element.getAttribute('lang')!==value.lang)element.setAttribute('lang',value.lang);}
        else if(element.hasAttribute('lang'))element.removeAttribute('lang');
        descriptor.ownsLang=true;
      }else if(descriptor.ownsLang){element.removeAttribute('lang');descriptor.ownsLang=false;}
    }else{
      for(const child of element.children){
        if(!ownedParts.has(child)){console.warn('VTTI18n.module: label contains foreign elements; left unchanged',element);return;}
      }
      const doc=element.ownerDocument || document;
      element.replaceChildren(...value.parts.map(part=>{
        if(part.kind==='text')return doc.createTextNode(part.text);
        const bdi=doc.createElement('bdi');if(part.lang)bdi.setAttribute('lang',part.lang);
        bdi.textContent=part.text;ownedParts.add(bdi);return bdi;
      }));
    }
    descriptor.signature=value.signature;
  }
  function bind(element,slot,descriptor){
    let slots=bindings.get(element);if(!slots){slots=new Map();bindings.set(element,slots);}
    const previous=slots.get(slot);
    if(previous?.ownsLang && descriptor.mode==='leaf')descriptor.ownsLang=true;
    slots.set(slot,descriptor);
    if(!element.hasAttribute(BOUND))element.setAttribute(BOUND,'');
    // The first resolve runs immediately, also on a node that is not yet in the document.
    try{writeSlot(element,slot,descriptor);}catch(error){console.error(error);}
    return element;
  }
  const descriptorOf=(source,parameters,mode)=>({source:String(source),params:isRecord(parameters)?{...parameters}:{},mode,signature:null,ownsLang:false});
  function setText(element,source,parameters={}){
    if(element?.nodeType!==1){console.error('VTTI18n.module.setText needs an element');return element;}
    if(element.hasAttribute('data-ui-key')){console.error('VTTI18n.module.setText: text is owned by data-ui-key',element);return element;}
    if(['input','textarea','select'].includes(element.localName)){console.error('VTTI18n.module.setText: form controls are not text leaves',element);return element;}
    if(element.firstElementChild){console.error('VTTI18n.module.setText: bind the text span, not an element with children',element);return element;}
    // An implicit option value is its text; make it explicit before the text changes.
    if(element.localName==='option' && !element.hasAttribute('value'))element.setAttribute('value',element.value);
    return bind(element,'text',descriptorOf(source,parameters,'leaf'));
  }
  function setAttr(element,attribute,source,parameters={}){
    if(element?.nodeType!==1 || !BOUND_ATTRIBUTES.includes(attribute)){console.error('VTTI18n.module.setAttr: unsupported target',attribute);return element;}
    if(element.hasAttribute('data-ui-'+attribute)){console.error('VTTI18n.module.setAttr: attribute is owned by data-ui-'+attribute,element);return element;}
    return bind(element,'attr:'+attribute,descriptorOf(source,parameters,'attr'));
  }
  function label(source,parameters={},tag='span'){
    const element=document.createElement(LABEL_TAGS.has(tag)?tag:'span');
    return bind(element,'text',descriptorOf(source,parameters,'label'));
  }
  function clearBinding(element,slot){
    if(element?.nodeType!==1)return;
    const slots=bindings.get(element);
    if(slots){
      const release=name=>{
        const descriptor=slots.get(name);if(!descriptor)return;
        if(name==='text' && descriptor.ownsLang)element.removeAttribute('lang');
        slots.delete(name);
      };
      if(slot===undefined || slot===null)for(const name of [...slots.keys()])release(name);else release(String(slot));
      if(slots.size)return;
      bindings.delete(element);
    }
    element.removeAttribute(BOUND);
  }
  function refreshBindings(root=document){
    if(!root)return;
    const live=root.nodeType===9 || root.isConnected===true;
    const nodes=[];
    if(root.nodeType===1 && root.hasAttribute(BOUND))nodes.push(root);
    if(root.querySelectorAll)nodes.push(...root.querySelectorAll('['+BOUND+']'));
    for(const element of nodes){
      if(live && !element.isConnected)continue;
      const slots=bindings.get(element);
      if(!slots){element.removeAttribute(BOUND);continue;} // copied marker (cloneNode) without an owner
      for(const [slot,descriptor] of slots){try{writeSlot(element,slot,descriptor);}catch(error){console.error(error);}}
    }
  }
  // Only explicitly marked authored labels enter either translator. Rule/user text is untouched.
  const rulesI18n=Object.freeze({locale:()=>contentLocale(),
    t:(key,parameters={})=>localized(key,parameters,contentLocale()),
    literal:(source,parameters={})=>{
      const key=bySource.get(source);
      return key?localized(key,parameters,contentLocale()):String(source).replace(/\{([a-zA-Z0-9_]+)\}/g,(m,k)=>own(parameters,k)?String(parameters[k]):m);
    },
    translate:(root=document)=>translate(root,true),
    setText,setAttr,label,clear:clearBinding,
    refresh:(root=document)=>refreshBindings(root),
    useResolver:resolver=>{ruleResolver=typeof resolver==='function'?resolver:null;}});
  function translateAll(root=document){
    translate(root);rulesI18n.translate(root);
    const scopes=[],sites=[];
    if(root.matches?.('[data-rules-locale-scope]'))scopes.push(root);
    if(root.querySelectorAll)scopes.push(...root.querySelectorAll('[data-rules-locale-scope]'));
    if(root.matches?.('[data-site-locale-scope]'))sites.push(root);
    if(root.querySelectorAll)sites.push(...root.querySelectorAll('[data-site-locale-scope]'));
    for(const scope of scopes)if(scope.lang!==contentLocale())scope.lang=contentLocale();
    for(const scope of sites)if(!scope.hasAttribute('data-rules-locale-scope') && scope.lang!==language)scope.lang=language;
    refreshBindings(root);
  }
  function number(value,maximumFractionDigits=2){return new Intl.NumberFormat(language==='en'?'en-US':'de-DE',{maximumFractionDigits}).format(value);}
  function formatDistance(meters){return `${number(prefs.unit==='ft'?Number(meters)/.3:Number(meters))} ${prefs.unit}`;}
  function luminance(hex){
    if(!/^#[\da-f]{6}$/i.test(hex || ''))return null;
    const values=[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255).map(c=>c<=.04045?c/12.92:((c+.055)/1.055)**2.4);
    return .2126*values[0]+.7152*values[1]+.0722*values[2];
  }
  function contrast(a,b){const x=luminance(a),y=luminance(b);return x===null || y===null?0:(Math.max(x,y)+.05)/(Math.min(x,y)+.05);}
  // Night palette (owner decision 2026-11-17): Edo #5E4A8C, Gray #8A8A8A, Ink #1C1C1C, Natural #F8F4E9.
  // Edo/Ink is 2.30:1, so Edo is only a filled surface with Natural text (6.74:1); text, links and
  // focus use the documented sRGB mixture Edo 50 % + Natural 50 % (6.82:1 on Ink).
  const NIGHT=Object.freeze({edo:'#5e4a8c',gray:'#8a8a8a',ink:'#1c1c1c',natural:'#f8f4e9',edoLight:'#ab9fbb'});
  let branding=null;
  let appliedRulesLocale=null;
  function apply(){
    // Additive pre-switch signal: dispatched before any presentation write, and only when the
    // resolved rules locale actually differs from the last applied one (never on first apply).
    const rulesLocale=contentLocale();
    if(appliedRulesLocale!==null && appliedRulesLocale!==rulesLocale){
      const from=appliedRulesLocale;appliedRulesLocale=rulesLocale;
      try{window.dispatchEvent(new CustomEvent('vtt:ruleslocalewillchange',{detail:{from,to:rulesLocale}}));}catch(error){console.error(error);}
    }
    appliedRulesLocale=rulesLocale;
    const root=document.documentElement;root.dataset.vttTheme=prefs.theme;root.dataset.vttAccent=prefs.accent;root.dataset.vttStickyPortrait=String(prefs.stickyPortrait);root.lang=language;
    root.style.colorScheme=prefs.theme==='night'?'dark':'light';
    const night=prefs.theme==='night',paper=night?NIGHT.ink:'#f8f3e9';
    const safe={default:night?NIGHT.edoLight:'#713536',bronze:night?'#e4c17f':'#754c19',teal:night?'#96dac8':'#245b50'};
    const candidate=!night && prefs.accent==='default'?(branding?.primary_color || branding?.accent_color):null;
    const accent=candidate && contrast(candidate,paper)>=4.5?candidate:safe[prefs.accent];
    // An explicit bronze/teal choice stays both accent and action color; only the night default fills with Edo.
    const action=night && prefs.accent==='default'?NIGHT.edo:accent;
    const [light,dark]=night?[NIGHT.natural,NIGHT.ink]:['#ffffff','#19151d'];
    root.style.setProperty('--ui-accent',accent);
    root.style.setProperty('--ui-action-bg',action);
    root.style.setProperty('--ui-action-text',contrast(action,light)>=contrast(action,dark)?light:dark);
    if(document.body)document.body.dataset.sheetTheme=prefs.theme;
    for(const [id,value] of [['sfTheme',prefs.theme],['sfUnits',prefs.unit]]){const node=document.getElementById(id);if(node)node.value=value;}
    window.SheetFeedback?.applyDisplay?.({...prefs});
    translateAll();
    window.dispatchEvent(new CustomEvent('vtt:displaychange',{detail:{...prefs}}));
  }
  function update(changes){
    prefs=clean({...prefs,...changes});
    try{
      localStorage.setItem(KEY,JSON.stringify(prefs));
      const previous=JSON.parse(localStorage.getItem('vtt.sheet.display.v1') || '{}');
      localStorage.setItem('vtt.sheet.display.v1',JSON.stringify({...previous,theme:prefs.theme,unit:prefs.unit}));
    }catch(_){}
    apply();return {...prefs};
  }
  function element(tag,label){const node=document.createElement(tag);if(label!==undefined)node.textContent=literal(label);return node;}
  // The rule-text edition a page should open without an explicit locale in its URL.
  const resolveContent=(value)=>value.contentLanguage==='auto'?value.language:value.contentLanguage;
  function contentLocale(){return prefs.contentLanguage==='auto'?language:prefs.contentLanguage;}
  // Editions that actually exist on this server (public list). Expansions stay tied to the
  // edition they build on; nothing is offered that the server does not publish.
  let editionsPromise=null;
  function editions(){
    if(!editionsPromise){
      editionsPromise=fetch('/api/rulesets',{credentials:'same-origin'}).then(response=>response.ok?response.json():{rulesets:[]}).then(data=>{
        const out={originals:[]};
        for(const book of (data && data.rulesets) || []){
          if(!book || typeof book.readerUrl!=='string')continue;
          if(book.rulesetId==='srd-5.2.1-de')out.de={rulesetId:book.rulesetId,title:book.title,readerUrl:'/regelwerk?locale=de'};
          else if(book.rulesetId==='srd-5.2.1-en')out.en={rulesetId:book.rulesetId,title:book.title,readerUrl:book.readerUrl};
          else if(book.kind==='original')out.originals.push({rulesetId:book.rulesetId,title:book.title,readerUrl:book.readerUrl,locale:book.locale || 'de'});
        }
        return out;
      }).catch(()=>({originals:[]}));
    }
    return editionsPromise;
  }
  // One commit path for "Anwenden" and "Auf Standard zurücksetzen": only the display key and the
  // sheet's theme/unit mirror are written; drafts, auth cookies and other storage stay untouched.
  function commit(next){
    const previousContent=resolveContent({...prefs,language}),nextValues=clean(next),reload=nextValues.language!==language;
    update(nextValues);
    const nextContent=resolveContent(nextValues);
    if(!reload && nextContent===previousContent)return;
    // Changing a language here is explicit; automatically pinned content URLs must
    // not keep the previous edition. Ordinary deep links stay explicit.
    const target=new URL(location.href);
    if(target.pathname==='/regelwerk/compendium'){
      const type=target.searchParams.get('type');target.search='';
      target.searchParams.set('locale',nextContent);if(type)target.searchParams.set('type',type);
      target.hash='';location.assign(target.href);
    }else if(target.pathname==='/regelwerk'||/^\/regelwerk\/5\.2\.1\/(?:de|en)(?:\/|$)/.test(target.pathname)){
      location.assign('/regelwerk?locale='+nextContent);
    }else if(reload)location.reload();
  }
  function open(){
    let dialog=document.getElementById('vttDisplayDialog');if(dialog){dialog.showModal();return;}
    dialog=element('dialog');dialog.id='vttDisplayDialog';dialog.className='vtt-display-dialog';dialog.setAttribute('aria-labelledby','vttDisplayTitle');
    const title=element('h2',globalThis.VTTUi('Einstellungen'));title.id='vttDisplayTitle';dialog.append(title);
    const values={};
    for(const [key,label,options] of [
      ['theme',globalThis.VTTUi("Darstellung"),[['paper',globalThis.VTTUi("Pergament")],['night',globalThis.VTTUi("Nacht")]]],
      ['language',globalThis.VTTUi("Sprache der Oberfläche"),[['de',globalThis.VTTUi("Deutsch")],['en',globalThis.VTTUi("English")]]],
      // Edition names are the published book names and stay as published.
      ['contentLanguage',globalThis.VTTUi("Sprache der Regeltexte"),[['auto',globalThis.VTTUi("Wie die Oberfläche")],['de','Deutsch · SRD 5.2.1'],['en','English · SRD 5.2.1']]],
      ['unit',globalThis.VTTUi("Entfernungen"),[['m',globalThis.VTTUi("Meter")],['ft',globalThis.VTTUi("Feet")]]],
      ['accent',globalThis.VTTUi("Sicherer Farbakzent"),[['default',globalThis.VTTUi("Standard")],['bronze',globalThis.VTTUi("Bronze")],['teal',globalThis.VTTUi("Petrol")]]],
    ]){
      const row=element('label',label),select=element('select');select.id='vttDisplay-'+key;
      for(const [value,text] of options){const option=element('option',text);option.value=value;select.append(option);}
      select.value=prefs[key];values[key]=select;row.append(select);dialog.append(row);
    }
    // Only editions this server publishes can be chosen; a stored but missing one stays visible as unavailable.
    editions().then(found=>{
      for(const option of values.contentLanguage.options){
        if(option.value==='auto')continue;
        const missing=!found[option.value];option.disabled=missing;
        if(missing && !option.textContent.endsWith(')'))option.textContent+=' ('+literal(globalThis.VTTUi('nicht verfügbar'))+')';
      }
    });
    const portrait=element('label'),check=element('input');check.type='checkbox';check.id='vttDisplay-stickyPortrait';check.checked=prefs.stickyPortrait;portrait.append(check,element('span',globalThis.VTTUi("Porträt beim Scrollen sichtbar halten (große Ansichten)")));dialog.append(portrait);
    dialog.append(element('p',globalThis.VTTUi('Regelwerk und Compendium öffnen die gewählte Sprache der Regeltexte, wenn diese Ausgabe vorhanden ist. Namen und gespeicherte Spielwerte bleiben erhalten. Präferenzen gelten in diesem Browser.')));
    const actions=element('div');actions.className='vtt-display-actions';const cancel=element('button',globalThis.VTTUi("Abbrechen"));cancel.type='button';cancel.addEventListener('click',()=>dialog.close());
    const reset=element('button',globalThis.VTTUi('Auf Standard zurücksetzen'));reset.type='button';reset.id='vttDisplayReset';reset.className='vtt-display-reset';
    const save=element('button',globalThis.VTTUi("Anwenden"));save.type='button';save.id='vttDisplayApply';const explain=element('p');explain.setAttribute('role','status');
    const changed=()=>{const reload=values.language.value!==language;save.textContent=literal(reload?globalThis.VTTUi("Anwenden und Seite neu laden"):globalThis.VTTUi("Anwenden"));explain.textContent=literal(reload?globalThis.VTTUi("Für die neue UI-Sprache wird die Seite neu geladen."):globalThis.VTTUi("Darstellung und Entfernungen werden direkt angepasst."));};
    values.language.addEventListener('change',changed);changed();
    save.addEventListener('click',()=>{const next=Object.fromEntries([...Object.entries(values).map(([key,node])=>[key,node.value]),['stickyPortrait',check.checked]]);dialog.close();commit(next);});
    reset.addEventListener('click',()=>{dialog.close();commit({...defaults});});
    actions.append(reset,cancel,save);dialog.append(explain,actions);dialog.addEventListener('close',()=>dialog.remove());document.body.append(dialog);dialog.showModal();
  }
  // These adapters consume only API diagnostics, never rule/user document fields.
  function apiError(body={}){
    const code=body.error || body.code || '';
    const known={forbidden:'Dafür fehlt dir die Berechtigung.',not_found:'Das wurde nicht gefunden.','not found':'Das wurde nicht gefunden.',
      version_conflict:'Der Eintrag wurde inzwischen geändert. Bitte neu laden.','source-changed':'Der Eintrag wurde inzwischen geändert. Bitte neu laden.',
      table_context_required:'Bitte über den Kampagnen-Hub erneut am Tisch Platz nehmen.',table_context_invalid:'Bitte über den Kampagnen-Hub erneut am Tisch Platz nehmen.',
      invalid_scale:'Maßstab: 0,01 bis 1.000.000 Meter pro Feld, höchstens vier Nachkommastellen, oder unkalibriert.',
      request_in_progress:'Die Aktion wird noch verarbeitet. Bitte kurz warten.',action_catalog_changed:'Die verfügbaren Aktionen haben sich geändert. Bitte neu laden.'};
    if(known[code])return literal(known[code]);
    const detail=body.detail || body.message;
    if(detail && (language==='de' || bySource.has(detail)))return literal(detail);
    return literal('Die Anfrage ist fehlgeschlagen. Bitte versuche es erneut.');
  }
  function report(entry,profile){
    if(language==='de')return entry.message;
    const path=String(entry.path || '');
    const messages={edition:'2024 rules.', 'edition-assumed':'No edition specified; using 2024, as in the editor.',
      'edition-2014':'2014 species are not supported. Create a 2024 revision for this character creator.',
      'edition-unknown':'Unknown rules edition. Select 2024.',formula:'Only a fixed numeric value is supported; remove the formula.',
      'out-of-range':'Use a value greater than 0 and at most 1000.',units:'Only feet (ft) or meters (m) are supported.',
      'walk-missing':'Enter a walking speed in Eagle, for example 30 ft.', 'size-missing':'Add a Size advancement in Eagle.',
      'size-invalid':'Select at least one supported size in the Size advancement.', 'creature-type-missing':'Select a creature type in Eagle, for example Humanoid.',
      'skill-options':'Choose at least two distinct skills from the catalog.', 'action-kind':'Only object-telekinesis (move an unattended object) is supported.',
      'action-activation':'Choose action or bonus-action.', 'action-uses':'Only at-will uses are supported.',
      'name-invalid':'Enter a species name with 1 to 100 characters.', 'not-species':'Select an Eagle Species document.',
      'no-darkvision':'No darkvision.',text:'Description is displayed as plain text; it creates no rules.',
      trait:'Displayed as narrative text without automation.', 'senses-note':'Special senses are displayed as text.',
      coins:'Starting equipment: coin package B, 50 gp.',profile:'Typed, immutable revision: '+(profile?.entry?.name || ''),
      grant:'Applied once from this revision.', 'skill-choice':'Proficiency choice converted; the player chooses a skill.'};
    const fields={'type':'Choose a background or feat in Eagle.','name':'Enter a name with 1 to 100 characters.',
      'supplement.abilities':'Choose exactly three distinct abilities.','supplement.skills':'Choose exactly two distinct skills.',
      'supplement.featId':'Choose an accessible published Origin feat.','supplement.toolId':'Choose a catalog tool or leave it empty.',
      'supplement.category':'Choose Origin feat or General feat.','supplement.minLevel':'Origin feat: level 1. General feat: minimum level 4 to 20.',
      'supplement.prerequisite':'Use a known ability and a minimum score from 3 to 20. Origin feats have no additional prerequisite.',
      'effects':'Remove Active Effects; they are not executed.', 'system.description.value':'Use plain description text without inline rolls or Foundry references (maximum 6000 characters).'};
    if(messages[entry.code])return messages[entry.code];
    if(entry.status==='blocked')return fields[path] || 'Unsupported rule or invalid value. Remove it or use the supported VTT controls.';
    return entry.status==='narrative'?'Displayed as narrative text without automation.':entry.status==='ignored'?'Ignored; no rules effect.':'Converted from the source field.';
  }
  function installEagle(){
    const i18n=window.game?.i18n;if(!i18n || i18n.vttDisplayInstalled)return;
    const original=i18n.localize.bind(i18n),format=i18n.format.bind(i18n);
    i18n.localize=key=>messages[key]?t(key):original(key);
    i18n.format=(key,parameters={})=>messages[key]?t(key,parameters):format(key,parameters);
    i18n.lang=language;i18n.vttDisplayInstalled=true;
  }
  window.VTTI18n={t,literal,translate:root=>translate(root),error:apiError,report,installEagle,locale:()=>language,contentLocale,module:()=>rulesI18n};
  globalThis.VTTUi=(source,parameters={})=>literal(source,parameters);
  globalThis.VTTUiHTML=source=>literal(source).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  window.VTTDisplay={get:()=>({...prefs}),update,open,formatDistance,number,contrast,nightPalette:()=>({...NIGHT}),
    defaults:()=>({...defaults}),reset:()=>commit({...defaults}),editions,contentLocale};
  apply();
  document.addEventListener('DOMContentLoaded',()=>{
    apply();
    new MutationObserver(records=>{for(const record of records)for(const node of record.addedNodes)if(node.nodeType===1)translateAll(node);}).observe(document.body,{childList:true,subtree:true});
    fetch('/api/theme/settings',{credentials:'include'}).then(response=>response.ok?response.json():null).then(data=>{branding=data?.theme || null;apply();}).catch(()=>{});
  });
  window.addEventListener('storage',event=>{if(event.key===KEY){try{prefs=clean(JSON.parse(event.newValue || '{}'));apply();}catch(_){}}});
})();
