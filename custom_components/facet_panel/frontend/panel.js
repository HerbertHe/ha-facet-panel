/* SPDX-License-Identifier: GPL-3.0-only */
const words = {
  en: {title:"智控面板", panel:"Panel", sub:"Choose exactly what appears on each panel.", rooms:"Rooms & devices", context:"Environment & voice", save:"Save & sync", sync:"Sync now", preview:"Preview", online:"Online", offline:"Unavailable", actions:"HA action permission", allowed:"Allowed", blocked:"Not allowed", search:"Search by room, device or entity", filter:"Show eligible only", order:"Order", alias:"Display name", area:"Room override", automatic:"Automatic", visible:"Visible", favorite:"Favorite", default:"Default", show:"Show", hide:"Hide", device:"No device", room:"Room", entries:"Entities", previewTitle:"480 × 320 catalog preview", previewHint:"Layout illustration; the firmware renders your actual controls.", notice:"Send notice", noticeDesc:"Text only. The panel plays voice only when its speaker control is tapped.", noticePlaceholder:"Task complete…", send:"Send", configId:"Config entry ID", status:"Status", actionsHint:"Enable Allow the device to perform Home Assistant actions in the ESPHome integration if disabled.", weather:"Outdoor weather", temperature:"High/low supplemental source", warning:"Weather warnings", mesh:"Mesh status", automaticEnvironment:"Automatic outdoor & mesh", autoEnvironmentHelp:"Outdoor weather, humidity, warnings and daily forecast automatically use QWeather Pro only. Xiaomi BLE Mesh status is detected automatically.", indoorSensors:"Indoor sensors (optional)", indoor_temperature:"Indoor temperature", indoor_humidity:"Indoor humidity", indoor_co2:"Indoor CO₂", indoorHelp:"Select only indoor measurement entities. Unconfigured or unavailable values are shown as unavailable.", automaticSource:"Automatic", activeSource:"Current source", noSource:"No matching entity detected", afterSave:"Applies after saving", offSource:"Disabled", tts:"TTS engine", player:"Media player", ttsLanguage:"Speech language", ttsAuto:"Automatic (Chinese for Google Translate Chinese text)", ttsReady:"Voice ready", ttsUnavailable:"Voice not configured or unavailable", optional:"None / automatic", noPanels:"Add a FACET panel via Settings → Devices & services → Add integration → 智控面板.", noEntities:"No entities match.", saving:"Saving…", saved:"Saved; catalog sync queued.", syncQueued:"Sync queued.", sent:"Notice sent to the panel.", unsaved:"Unsaved changes", switchPanel:"Discard unsaved changes and switch panel?", lastSync:"Last checked", none:"Not yet", v1:"Legacy protocol (disable legacy YAML before using Manager)", v2:"Protocol v2 · complete snapshots", technical:"Technical areas and unassigned controls are hidden by default. Remote buttons are opt-in.", excluded:{invalid:"Invalid", panel_device:"Panel itself", diagnostic_or_hidden:"Diagnostic / hidden", unsupported:"Unsupported", label_hidden:"facet_hide label", sensitive:"Sensitive control"}, onlyControl:"The manager curates the display; it is not an access-control boundary for already paired ESPHome devices.",  refresh:"Refresh", edit:"Configure", current:"Current catalog", autoNote:"Default applies room, category and remote-button rules.", invalid:"Cannot load FACET Manager"},
  zh: {title:"智控面板", panel:"智控面板", sub:"为每块面板独立配置真正需要的设备。", rooms:"房间与设备", context:"环境与通知", save:"保存并同步", sync:"立即同步", preview:"预览", online:"在线", offline:"不可用", actions:"HA 操控权限", allowed:"已允许", blocked:"未允许", search:"搜索房间、设备或实体", filter:"仅显示可用实体", order:"顺序", alias:"显示名称", area:"覆盖房间", automatic:"自动", visible:"显示", favorite:"收藏", default:"默认", show:"显示", hide:"隐藏", device:"未关联设备", room:"房间", entries:"实体", previewTitle:"480 × 320 面板目录预览", previewHint:"此处为布局示意，实际控件由固件绘制。", notice:"发送通知", noticeDesc:"仅发送文字，点击面板扬声器后才播报。", noticePlaceholder:"任务已完成…", send:"发送", configId:"配置条目 ID", status:"状态", actionsHint:"如未允许，请前往 ESPHome 集成启用「允许设备执行 Home Assistant 操作」。", weather:"室外天气", temperature:"最高/最低温补充数据", warning:"气象预警", mesh:"组网状态", automaticEnvironment:"室外及组网 · 自动", autoEnvironmentHelp:"室外天气、温湿度、预警和预报仅自动读取和风天气 Pro；米家蓝牙 Mesh 状态自动识别。", indoorSensors:"室内传感器（可选）", indoor_temperature:"室内温度", indoor_humidity:"室内湿度", indoor_co2:"室内 CO₂", indoorHelp:"请选择实际室内传感器，未配置或不可用时不显示虚假数值。", automaticSource:"自动", activeSource:"当前数据源", noSource:"未发现匹配的实体", afterSave:"保存后生效", offSource:"不启用", tts:"TTS 引擎", player:"媒体播放器", ttsLanguage:"播报语言", ttsAuto:"自动（谷歌翻译遇到中文优先普通话）", ttsReady:"语音可用", ttsUnavailable:"语音未配置或不可用", optional:"无 / 自动", noPanels:"通过 设置 → 设备与服务 → 添加集成 → 智控面板（FACET Manager），添加设备。", noEntities:"暂无匹配的实体。", saving:"正在保存…", saved:"已保存，等待同步。", syncQueued:"同步已排队。", sent:"已发送到面板。", unsaved:"有未保存的修改", switchPanel:"丢弃未保存的修改并切换面板？", lastSync:"最近检查", none:"尚未同步", v1:"旧版协议（请先停用原 YAML 同步）", v2:"协议 v2 · 完整快照", technical:"默认隐藏技术区域及未分区控制，遥控按钮需手动启用。", excluded:{invalid:"无效",panel_device:"面板自身",diagnostic_or_hidden:"诊断或隐藏实体",unsupported:"不支持",label_hidden:"facet_hide 标签",sensitive:"敏感操作"}, onlyControl:"本管理器负责配置显示内容，并非 ESPHome 已配对设备的权限隔离层。", refresh:"刷新",edit:"设置",current:"当前目录",autoNote:"默认按照区域、实体类别及遥控按钮规则过滤。",invalid:"无法加载智控面板"}
};
const css = `
:host{color-scheme:light;display:block;color:var(--primary-text-color,#152034);font:14px var(--paper-font-body1_-_font-family,system-ui,sans-serif);height:100vh;height:100dvh;max-height:100%;min-height:0;overflow:hidden;background:var(--primary-background-color,#eef2f8)}
:host([data-dark]){color-scheme:dark} *{box-sizing:border-box} button,input,select,textarea{font:inherit} button{cursor:pointer}button:disabled{opacity:.5;cursor:wait}
/* Match HA 2026.12 ha-top-app-bar-fixed when the native component is not
   already registered. Both paths use the same --header-height and theme vars. */
.native-shell{display:block;height:100%;min-height:0}
.native-title{display:inline;margin:0;font:inherit;line-height:inherit}
.panel-shell{display:flex;flex-direction:column;height:100%;min-height:0}
.panel-header{flex:none;padding-top:var(--safe-area-inset-top,0px);background-color:var(--app-header-background-color,var(--primary-color,var(--card-background-color,#fff)));color:var(--app-header-text-color,var(--primary-text-color,#172034));z-index:4}
.panel-header-row{height:var(--header-height,56px);box-sizing:border-box;display:flex;align-items:center;padding:0 var(--ha-space-3,12px);border-bottom:var(--app-header-border-bottom,1px solid var(--divider-color,transparent));min-width:0}
.panel-title{display:block;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;margin:0;font-size:var(--ha-font-size-xl,20px);font-weight:var(--ha-font-weight-normal,400);line-height:var(--header-height,56px);padding-inline-start:var(--ha-space-6,24px)}
:host([data-narrow]) .panel-title{padding-inline-start:var(--ha-space-2,8px)}
.panel-scroller{flex:1;min-height:0;overflow:auto;padding-bottom:var(--safe-area-inset-bottom,0px);padding-right:var(--safe-area-inset-right,0px)}
.wrap{max-width:1500px;margin:auto;padding:18px 24px 40px}
.page-tools{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:16px}.page-tools p{margin:0;line-height:1.5}
.muted{color:var(--secondary-text-color,#657084)}.grow{flex:1;min-width:0}.top-actions{display:flex;flex-wrap:wrap;gap:8px;justify-content:flex-end}
button{min-height:44px;border:1px solid var(--divider-color,#ccd4e0);border-radius:8px;background:var(--card-background-color,#fff);color:var(--primary-text-color,#152034);padding:8px 14px;font-weight:550}
button.primary{background:#164d96;color:white;border-color:#164d96}button.primary:hover{background:#1f62b9}button:hover{filter:brightness(.97)}
button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:2px solid #4e9eff;outline-offset:2px}.summary{display:grid;grid-template-columns:minmax(0,1.65fr) minmax(0,1fr) minmax(0,1fr);gap:12px;margin-bottom:20px}.summary-card{display:grid;grid-template-rows:17px 44px minmax(16px,auto);gap:8px;align-content:start;min-width:0}.summary-label{font-size:12px;line-height:17px;font-weight:550;color:var(--secondary-text-color,#657084)}.summary-body{height:44px;display:flex;align-items:center;min-width:0}.summary-meta{font-size:12px;line-height:1.4;margin:0;color:var(--secondary-text-color,#657084);overflow-wrap:anywhere}
.box,.group{border:1px solid var(--divider-color,#dbe1ec);background:var(--card-background-color,#fff);border-radius:12px;padding:16px;box-shadow:0 2px 8px #00000008;min-width:0}
.box strong{display:block;margin-top:6px;font-size:16px}.tag{display:inline-block;border-radius:4px;padding:4px 8px;font-size:12px;font-weight:650;background:#dae8ff;color:#164d96}.tag.good{background:#d6f0e1;color:#186335}.tag.warn{background:#ffe8bb;color:#754600}.alert{margin:8px 0 16px;padding:12px;border-left:3px solid #d99222;background:#d992221c;overflow-wrap:anywhere}
.tabbar{display:flex;gap:5px;border-bottom:1px solid var(--divider-color,#ccd4e0);margin:0 0 18px}.tabbar button{border:none;background:transparent;border-radius:0;min-height:46px;color:var(--secondary-text-color,#657084);border-bottom:3px solid transparent}.tabbar button.active{color:var(--primary-text-color,#152034);border-color:#326dc8;font-weight:700}
.main{display:grid;grid-template-columns:minmax(0,1fr) minmax(300px,370px);gap:20px;align-items:start}.aside{position:sticky;top:12px}.toolbar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:16px}.search{flex:1;min-width:160px}
input:not([type=checkbox]),select,textarea{min-height:44px;color:var(--primary-text-color,#152034);background:var(--input-fill-color,var(--primary-background-color,#f6f8fc));border:1px solid var(--input-idle-line-color,var(--divider-color,#cbd3e0));border-radius:8px;padding:10px 12px;min-width:0;max-width:100%}
.select-wrap{display:flex;align-items:center;position:relative;min-width:0;max-width:100%;width:100%}
.select-wrap select{-webkit-appearance:none;appearance:none;box-sizing:border-box;width:100%;height:44px;padding:0 32px 0 12px;line-height:normal;text-overflow:ellipsis;white-space:nowrap;cursor:pointer;background-clip:padding-box}
.select-wrap select:disabled{opacity:.56;cursor:not-allowed}
.select-wrap select:hover:not(:disabled){border-color:var(--secondary-text-color,#657084)}
.select-wrap select:focus-visible{border-color:var(--primary-color,#326dc8);outline:2px solid var(--primary-color,#326dc8);outline-offset:1px}
.select-caret{position:absolute;right:14px;top:50%;width:8px;height:8px;border-right:2px solid var(--secondary-text-color,#657084);border-bottom:2px solid var(--secondary-text-color,#657084);transform:translateY(-70%) rotate(45deg);pointer-events:none}
.select-wrap:has(select:disabled) .select-caret{opacity:.45}input[type=checkbox]{accent-color:#164d96;width:18px;height:18px}.check{display:inline-flex;align-items:center;gap:6px;white-space:nowrap}
.group{margin-bottom:12px;padding:0;overflow:hidden}.group>summary{cursor:pointer;list-style:none;padding:14px 16px;display:flex;align-items:center;gap:10px;font-size:15px;font-weight:650}.group>summary::-webkit-details-marker{display:none}.group>summary:after{content:"▾";margin-left:auto;color:var(--secondary-text-color,#657084)}.group:not([open])>summary:after{content:"›"}.group-body{padding:0 16px 12px}.room-config{display:grid;grid-template-columns:minmax(120px,1.2fr) minmax(100px,1fr) 80px;gap:8px;padding-bottom:12px;border-bottom:1px solid var(--divider-color,#ddd)}
label.field{display:flex;flex-direction:column;gap:6px;font-size:12px;color:var(--secondary-text-color,#657084);min-width:0}label.field input,label.field select{font-size:14px}
.device-head{font-weight:650;display:flex;gap:6px;align-items:center;margin:10px 0 2px}.device-head ha-icon{--mdc-icon-size:20px;color:var(--secondary-text-color,#657084)}
.entity{display:grid;grid-template-columns:minmax(0,1fr) 104px 64px;gap:8px;align-items:center;padding:8px 0;border-bottom:1px solid var(--divider-color,#e0e3eb)}.entity:last-child{border:none}.entity .hint{margin:3px 0}.entity .name{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:550}.entity .id{font-size:11px;overflow-wrap:anywhere;color:var(--secondary-text-color,#657084)}.entity .field select{max-width:100%}
.entity-config{display:grid;grid-template-columns:minmax(100px,1fr) minmax(110px,1fr) 70px;gap:7px;padding:4px 0;grid-column:1/-1}.entity-config summary{grid-column:1/-1;cursor:pointer;color:var(--secondary-text-color,#657084);font-size:12px}.entity-config:not([open])>*:not(summary){display:none}.excluded{font-size:11px;color:var(--secondary-text-color,#657084)}
.preview{padding:16px;}.preview h3,.box h3{margin:0 0 10px;font-size:15px}.screen{aspect-ratio:3/2;background:#070b12;color:#f4f8ff;padding:10px;display:flex;flex-direction:column;gap:8px;border:5px solid #263142;border-radius:5px;overflow:hidden}.screen-head{display:flex;align-items:center;justify-content:space-between;min-height:23px;font-size:14px;font-weight:650}.tiles{flex:1;min-height:0;display:grid;grid-template-columns:1fr 1fr;grid-template-rows:repeat(2,minmax(0,1fr));gap:6px}.tile{background:#103a78;display:flex;flex-direction:column;align-items:center;justify-content:center;min-width:0;padding:7px;text-align:center}.tile ha-icon{--mdc-icon-size:25px;margin-bottom:4px}.tile span{display:block;width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:12px}.tile small{color:#b6cdef;font-size:10px}.preview-nav{display:flex;gap:8px;align-items:center;margin-top:12px}.preview-nav .select-wrap{flex:1;min-width:0}.preview-nav button{padding:6px 10px}
.hint{font-size:12px;line-height:1.5;margin-top:12px}.context-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px;align-items:start}.context-stack{display:flex;flex-direction:column;gap:14px;min-width:0}.auto-source-row{display:grid;grid-template-columns:minmax(0,120px) minmax(0,1fr);gap:8px;align-items:center;padding:8px 0;border-bottom:1px solid var(--divider-color,#dbe1ec)}.auto-source-row:last-child{border-bottom:none}.auto-source-row strong{font-size:13px;line-height:1.5;margin:0;overflow-wrap:anywhere}.auto-source-row .source-hint{display:block;margin-top:2px}.context-grid .box{display:flex;flex-direction:column;gap:12px}.context-grid .box p{margin:0}.source-hint{font-size:11px;line-height:1.45;overflow-wrap:anywhere;color:var(--secondary-text-color,#657084)}.context-grid textarea{resize:vertical;min-height:100px}.panel-id{font-size:11px;overflow-wrap:anywhere}.info-line{min-height:20px;margin:6px 0 12px;font-size:13px}.info-line:empty{display:none}.error-line{color:var(--error-color,#bd4545)}.empty{padding:20px;text-align:center;color:var(--secondary-text-color,#657084)}
@media(max-width:920px){.main{grid-template-columns:1fr}.aside{position:static;order:-1}.preview{max-width:400px}.context-grid{grid-template-columns:1fr}.summary{grid-template-columns:1fr 1fr}.summary .box:first-child{grid-column:1/-1}}
@media(max-width:540px){.wrap{padding:14px 12px 30px}.page-tools{align-items:flex-start;flex-direction:column;gap:10px}.page-tools .grow{width:100%}.top-actions{width:100%}.top-actions button{flex:1}.summary{gap:8px}.box{padding:12px}.entity{grid-template-columns:minmax(0,1fr) 96px 58px}.select-wrap select{padding-left:9px;padding-right:28px}.select-caret{right:12px}.group-body{padding:0 10px 10px}.room-config,.entity-config{grid-template-columns:minmax(0,1fr) minmax(0,1fr) 66px}.group>summary{padding:12px}.preview{max-width:100%}}
`;

function element(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === "class") node.className = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "text") node.textContent = value;
    else if (key === "checked" || key === "disabled" || key === "open") node[key] = Boolean(value);
    else if (key === "value") node.value = value;
    else if (value !== undefined && value !== null) node.setAttribute(key, value);
  }
  for (const child of children.flat()) {
    if (child !== undefined && child !== null) node.append(child);
  }
  return node;
}
function icon(name) { return element("ha-icon", {icon: name}); }
function inputField(title, control) { return element("label", {class:"field"}, title, control); }
function selectValue(options, value, change, props={}) {
  const select = element("select", {...props, onchange:e=>change(e.target.value)});
  for(const [v,label] of options) select.append(element("option",{value:v,text:label}));
  select.value = value;
  return element("span",{class:"select-wrap"},select,element("span",{class:"select-caret","aria-hidden":"true"}));
}
function iconFor(kind) {
  return {light:"mdi:lightbulb",cover:"mdi:curtains",switch:"mdi:toggle-switch",fan:"mdi:fan",climate:"mdi:air-conditioner",button:"mdi:remote",scene:"mdi:palette",media_player:"mdi:speaker",input_boolean:"mdi:toggle-switch"}[kind] || "mdi:devices";
}

class FacetManagerPanel extends HTMLElement {
  constructor(){
    super(); this.attachShadow({mode:"open"});this.tab="rooms";this.panelId="";this.panels=[];this.data=null;this.draft=null;this.preview=[];this.previewRoom="";this.previewPage=0;this.onlyEligible=true;this.search="";this.loading=false;this.dirty=false;this.message="";this.error="";this.noticeText="";this.roots=null;this.loaded=false;this.contextRefresh=null;this.contextDirty=false;this.ttsInventory="";
  }
  set hass(value){
    const previous=this._hass?.locale?.language||this._hass?.language;
    this._hass=value;
    if(value)this.toggleAttribute("data-dark",Boolean(value.themes?.darkMode));
    const inventory=Object.keys(value?.states||{}).filter(id=>id.startsWith("tts.")).sort().map(id=>id+":"+(value.states[id].state==="unavailable")).join("|");
    const inventoryChanged=inventory!==this.ttsInventory;this.ttsInventory=inventory;
    if(!this.loaded&&value){this.loaded=true;this.init();}
    else if(value&&this.data){
      if(previous!==(value.locale?.language||value.language))this.render();
      if(inventoryChanged&&this.tab==="context")this.refreshContext();
    }
  }
  set narrow(value){this._narrow=Boolean(value);this.toggleAttribute("data-narrow",this._narrow);if(this.nativeShell)this.nativeShell.narrow=this._narrow;}
  get t(){return (this._hass?.locale?.language||this._hass?.language||"en").startsWith("zh")?words.zh:words.en;}
  async call(type, params={}){return this._hass.callWS({type:"facet_panel/"+type,...params});}
  async init(){
    this.render();
    try{
      if(!this._hass?.user?.is_admin) throw Error("Administrator only");
      this.panels=await this.call("panels");
      if(this.panels.length) await this.load(this.panels[0].entry_id); else this.render();
    }catch(err){this.error=err.message||this.t.invalid;this.render();}
  }
  async load(panel){
    if(this.dirty&&!window.confirm(this.t.switchPanel)) { this.render();return; }
    this.loading=true;this.error="";this.message="";this.render();
    try{
      const result=await this.call("describe",{panel});
      this.panelId=panel;this.apply(result);
    }catch(err){this.error=err.message;}finally{this.loading=false;this.render();}
  }
  async refreshContext(){
    if(!this.panelId||this.loading)return;
    if(this.contextRefresh){this.contextDirty=true;return;}
    const panel=this.panelId, current=this.data;
    const request=this.call("describe",{panel});
    this.contextRefresh=request;
    try{
      const result=await request;
      if(this.panelId!==panel||this.data!==current||this.loading)return;
      // Refresh available sources without replacing draft or catalog edits.
      const keys=["context_options","context_sources","notice_tts_ready"];
      let changed=false;
      for(const k of keys){
        if(JSON.stringify(this.data[k])!==JSON.stringify(result[k])){
          this.data[k]=result[k];changed=true;
        }
      }
      if(changed&&this.tab==="context")this.render();
    }catch(err){
      // The manual Refresh action still reports transport errors; retain
      // the last successful options during a transient disconnected state.
      console.debug("FACET context refresh unavailable");
    }finally{
      if(this.contextRefresh===request)this.contextRefresh=null;
      if(this.contextDirty){this.contextDirty=false;this.refreshContext();}
    }
  }
  apply(result){
    this.data=result;this.draft=structuredClone(result.settings);
    // Removed entities/rooms may have stale saved preferences; omit them from
    // the next replacement settings document rather than blocking all edits.
    const ids=new Set(result.entities.map(e=>e.id));
    for(const id of Object.keys(this.draft.entities)) if(!ids.has(id)) delete this.draft.entities[id];
    for(const id of Object.keys(this.draft.rooms)) if(!(id in result.areas)) delete this.draft.rooms[id];
    for(const k of Object.keys(result.context_options)) if(this.draft[k]&&!result.context_options[k].some(o=>o.id===this.draft[k])) this.draft[k]="";
    this.preview=result.catalog;this.previewRoom=result.catalog[0]?.id||"";this.previewPage=0;this.dirty=false;
  }
  changed(){this.dirty=true;if(this.statusLine){this.statusLine.textContent=this.t.unsaved;this.statusLine.className="info-line";}}
  updateEntity(id,key,value){const current=this.draft.entities[id]||{};if(value===undefined)delete current[key];else current[key]=value;this.draft.entities[id]=current;this.changed();}
  updateRoom(id,key,value){const current=this.draft.rooms[id]||{};if(value===undefined)delete current[key];else current[key]=value;this.draft.rooms[id]=current;this.changed();}
  async perform(type,params={},success=""){
    if(this.loading)return;
    this.loading=true;this.message="";this.error="";this.render();
    try{
      const result=await this.call(type,{panel:this.panelId,...params});
      if(type==="save")this.apply(result);
      if(type==="preview"){this.preview=result;if(!result.some(a=>a.id===this.previewRoom))this.previewRoom=result[0]?.id||"";this.previewPage=0;}
      if(type==="notice")this.noticeText="";
      this.message=success;
    }catch(err){this.error=err.message||String(err);}finally{this.loading=false;this.render();}
  }
  render(){
    if(!this.shadowRoot)return;
    const t=this.t;
    this.toggleAttribute("data-dark",Boolean(this._hass?.themes?.darkMode));
    const style=element("style",{text:css});
    const previousScroll=this.nativeShell?.scrollTarget instanceof HTMLElement?this.nativeShell.scrollTarget.scrollTop:(this.scroller?.scrollTop||0);
    const main=element("div",{class:"wrap"});
    let shell;
    if(customElements.get("ha-top-app-bar-fixed")){
      shell=element("ha-top-app-bar-fixed",{class:"native-shell"},element("h1",{slot:"title",class:"native-title",text:t.title}),main);
      shell.narrow=Boolean(this._narrow);
      this.nativeShell=shell;this.scroller=null;
    }else{
      const menu=element("ha-menu-button");
      const header=element("header",{class:"panel-header"},element("div",{class:"panel-header-row"},menu,element("h1",{class:"panel-title",text:t.title})));
      this.scroller=element("div",{class:"panel-scroller"},main);
      shell=element("div",{class:"panel-shell"},header,this.scroller);
      this.nativeShell=null;
    }
    this.shadowRoot.replaceChildren(style,shell);
    if(previousScroll)requestAnimationFrame(()=>{
      if(!shell.isConnected)return;
      const current=this.nativeShell?.scrollTarget instanceof HTMLElement?this.nativeShell.scrollTarget:this.scroller;
      if(current)current.scrollTop=previousScroll;
    });
    const actions=element("div",{class:"top-actions"},
      element("button",{disabled:this.loading||!this.data,onclick:()=>this.load(this.panelId),text:t.refresh}),
      element("button",{disabled:this.loading||!this.data,onclick:()=>this.perform("sync",{},t.syncQueued),text:t.sync}),
      element("button",{class:"primary",disabled:this.loading||!this.data,onclick:()=>this.perform("save",{settings:this.draft},t.saved),text:this.loading?t.saving:t.save}));
    main.append(element("div",{class:"page-tools"},element("div",{class:"grow"},element("p",{class:"muted",text:t.sub})),actions));
    this.statusLine=element("div",{class:"info-line"+(this.error?" error-line":""),role:"status",text:this.error||this.message||(this.dirty?t.unsaved:"")});main.append(this.statusLine);
    if(!this.data){if(!this.loading) main.append(element("div",{class:"box",text:t.noPanels}));return;}
    const d=this.data;
    const panel=selectValue(this.panels.map(p=>[p.entry_id,p.title||p.name]),this.panelId,p=>this.load(p),{id:"facet-panel-select",disabled:this.loading});
    const online=d.protocol>0;
    main.append(element("div",{class:"summary"},
      element("div",{class:"box summary-card"},element("label",{class:"summary-label",for:"facet-panel-select",text:t.panel}),panel,element("div",{class:"summary-meta panel-id",text:t.configId+": "+d.entry_id})),
      element("div",{class:"box summary-card"},element("div",{class:"summary-label",text:t.status}),element("div",{class:"summary-body"},element("span",{class:"tag "+(online?"good":"warn"),text:online?t.online:t.offline})),element("div",{class:"summary-meta",text:d.protocol===2?t.v2:d.protocol===1?t.v1:t.offline})),
      element("div",{class:"box summary-card"},element("div",{class:"summary-label",text:t.actions}),element("div",{class:"summary-body"},element("span",{class:"tag "+(d.allow_actions?"good":"warn"),text:d.allow_actions?t.allowed:t.blocked})),element("div",{class:"summary-meta",text:t.lastSync+": "+(d.last_sync?new Date(d.last_sync*1000).toLocaleString(this._hass?.locale?.language||undefined):t.none)}))));
    if(!d.allow_actions)main.append(element("div",{class:"alert",text:t.actionsHint}));
    if(d.error)main.append(element("div",{class:"alert",text:d.error}));
    main.append(element("nav",{class:"tabbar"},...["rooms","context"].map(tab=>element("button",{class:this.tab===tab?"active":"",onclick:()=>{this.tab=tab;this.render();if(tab==="context")this.refreshContext();},text:t[tab]}))));
    if(this.tab==="rooms")this.renderRooms(main);else this.renderContext(main);
    if(this.loading) for(const control of main.querySelectorAll("input,select,textarea,button")) control.disabled=true;
  }
  renderRooms(main){
    const t=this.t;
    const left=element("div");const aside=element("aside",{class:"aside"});
    main.append(element("div",{class:"main"},left,aside));
    const search=element("input",{class:"search",type:"search",placeholder:t.search,value:this.search,oninput:e=>{this.search=e.target.value;this.renderGroups();}});
    const check=element("label",{class:"check"},element("input",{type:"checkbox",checked:this.onlyEligible,onchange:e=>{this.onlyEligible=e.target.checked;this.renderGroups();}}),t.filter);
    left.append(element("div",{class:"toolbar"},search,check),element("p",{class:"hint muted",text:t.technical+" "+t.autoNote}));
    this.groupRoot=element("div");left.append(this.groupRoot);this.renderGroups();this.renderPreview(aside);
  }
  renderGroups(){
    const t=this.t,d=this.data;
    this.groupRoot.replaceChildren();
    const map=new Map();const q=this.search.trim().toLowerCase();
    for(const e of d.entities){
      if(this.onlyEligible&&!e.eligible)continue;
      const area=this.draft.entities[e.id]?.room||e.area||"__unassigned__";
      if(q&&![e.id,e.name,e.device,d.areas[area]].some(s=>(s||"").toLowerCase().includes(q)))continue;
      if(!map.has(area))map.set(area,[]);
      map.get(area).push(e);
    }
    if(!map.size){this.groupRoot.append(element("div",{class:"empty",text:t.noEntities}));return;}
    for(const [area,entities] of [...map].sort((a,b)=>(d.areas[a[0]]||"").localeCompare(d.areas[b[0]]||""))){
      const p=this.draft.rooms[area]||{};const body=element("div",{class:"group-body"});
      const alias=element("input",{value:p.alias||"",maxlength:48,placeholder:d.areas[area]||area,oninput:e=>this.updateRoom(area,"alias",e.target.value)});
      const visibility=selectValue([["",t.default],["true",t.show],["false",t.hide]],p.show===undefined?"":String(p.show),v=>this.updateRoom(area,"show",v===""?undefined:v==="true"));
      const order=element("input",{type:"number",min:0,max:9999,value:String(p.order??5000),onchange:e=>this.updateRoom(area,"order",Math.max(0,Math.min(9999,Math.trunc(Number(e.target.value)||0))))});
      body.append(element("div",{class:"room-config"},inputField(t.alias,alias),inputField(t.visible,visibility),inputField(t.order,order)));
      const groups=new Map();
      for(const e of entities){const key=e.device_id||e.id;if(!groups.has(key))groups.set(key,[]);groups.get(key).push(e);}
      for(const siblings of groups.values()){
        body.append(element("div",{class:"device-head"},icon(iconFor(siblings[0].kind)),siblings[0].device||siblings[0].name));
        for(const e of siblings)body.append(this.entityRow(e));
      }
      this.groupRoot.append(element("details",{class:"group",open:true},element("summary",{},icon("mdi:floor-plan"),p.alias||d.areas[area]||area,element("span",{class:"muted",text:String(entities.length)+" "+t.entries})),body));
    }
  }
  entityRow(e){
    const t=this.t,p=this.draft.entities[e.id]||{};
    const row=element("div",{class:"entity"},element("div",{},element("div",{class:"name",text:e.name,title:e.name}),element("div",{class:"id",text:e.id}),element("div",{class:"muted hint",text:e.eligible?(e.visible?t.show:t.hide)+" · "+e.state:t.excluded[e.excluded]||e.excluded})));
    if(!e.eligible){row.append(element("span",{class:"excluded",text:t.excluded[e.excluded]||e.excluded}),element("span"));return row;}
    const vis=selectValue([["",t.default],["true",t.show],["false",t.hide]],p.show===undefined?"":String(p.show),v=>this.updateEntity(e.id,"show",v===""?undefined:v==="true"),{"aria-label":t.visible});
    const fav=element("label",{class:"check"},element("input",{type:"checkbox",checked:p.favorite,onchange:v=>this.updateEntity(e.id,"favorite",v.target.checked)}),t.favorite);
    row.append(vis,fav);
    const alias=element("input",{value:p.alias||"",maxlength:48,placeholder:e.name,oninput:v=>this.updateEntity(e.id,"alias",v.target.value)});
    const area=selectValue([["",t.automatic],...Object.entries(this.data.areas)],p.room||"",v=>{this.updateEntity(e.id,"room",v);this.renderGroups();});
    const order=element("input",{type:"number",min:0,max:9999,value:String(p.order??5000),onchange:v=>this.updateEntity(e.id,"order",Math.max(0,Math.min(9999,Math.trunc(Number(v.target.value)||0))))});
    row.append(element("details",{class:"entity-config"},element("summary",{text:t.edit}),inputField(t.alias,alias),inputField(t.area,area),inputField(t.order,order)));
    return row;
  }
  renderPreview(aside){
    const t=this.t;this.previewContainer=element("div",{class:"box preview"});
    aside.append(this.previewContainer);this.updatePreview();
  }
  updatePreview(){
    const t=this.t;
    const a=this.preview.find(a=>a.id===this.previewRoom)||this.preview[0];
    const devices=a?.devices||[];const pages=Math.max(1,Math.ceil(devices.length/4));this.previewPage=Math.min(this.previewPage,pages-1);
    const tiles=devices.slice(this.previewPage*4,this.previewPage*4+4).map(d=>element("div",{class:"tile"},icon(iconFor(d.kind)),element("span",{text:d.name}),element("small",{text:d.state})));
    this.previewContainer.replaceChildren(element("h3",{text:t.previewTitle}),element("div",{class:"screen"},element("div",{class:"screen-head"},a?.name||t.rooms,element("small",{text:(this.previewPage+1)+"/"+pages})),element("div",{class:"tiles"},tiles)),
      element("div",{class:"preview-nav"},selectValue(this.preview.map(a=>[a.id,a.name]),a?.id||"",v=>{this.previewRoom=v;this.previewPage=0;this.updatePreview();}),element("button",{disabled:this.previewPage===0,onclick:()=>{this.previewPage--;this.updatePreview();},text:"‹","aria-label":"Previous"}),element("button",{disabled:this.previewPage===pages-1,onclick:()=>{this.previewPage++;this.updatePreview();},text:"›","aria-label":"Next"})),
      element("p",{class:"muted hint",text:t.previewHint}),
      element("button",{disabled:this.loading,onclick:()=>this.perform("preview",{settings:this.draft}),text:t.preview}),
      element("p",{class:"muted hint",text:t.onlyControl}));
  }
  renderContext(main){
    const t=this.t,d=this.data;
    const status=v=>t===words.zh?({connected:"已连接",disconnected:"未连接",unknown:"未知",unavailable:"不可用",on:"开启",off:"关闭",idle:"空闲"})[v]||v:v;
    const fields=keys=>keys.map(k=>{
      const options=d.context_options[k]||[];
      const label=e=>e.name+(!e.state||(k==="tts"&&e.state!=="unavailable")?"":" · "+status(e.state));
      const control=selectValue([["",t.offSource],...options.map(e=>[e.id,label(e)])],this.draft[k]||"",v=>{this.draft[k]=v;this.changed();});
      return inputField(t[k],control);
    });
    const autoRows=["weather","temperature","warning","mesh"].map(k=>{
      const source=d.context_sources?.[k];
      return element("div",{class:"auto-source-row"},element("div",{class:"muted",text:t[k]}),
        element("div",{},element("strong",{text:source?.name||t.noSource,title:source?.id||""}),
        source?.state?element("span",{class:"source-hint",text:status(source.state)}):null));
    });
    const language=element("input",{value:this.draft.tts_language||"",maxlength:35,placeholder:t.ttsAuto,oninput:e=>{this.draft.tts_language=e.target.value.trim();this.changed();}});
    const notice=element("textarea",{maxlength:500,placeholder:t.noticePlaceholder,oninput:e=>this.noticeText=e.target.value});notice.value=this.noticeText;
    main.append(element("div",{class:"context-grid"},
      element("div",{class:"context-stack"},
        element("section",{class:"box"},element("h3",{text:t.automaticEnvironment}),element("p",{class:"muted hint",text:t.autoEnvironmentHelp}),...autoRows),
        element("section",{class:"box"},element("h3",{text:t.indoorSensors}),element("p",{class:"muted hint",text:t.indoorHelp}),...fields(["indoor_temperature","indoor_humidity","indoor_co2"]))),
      element("section",{class:"box"},element("h3",{text:t.notice}),element("div",{},element("span",{class:"tag "+(d.notice_tts_ready?"good":"warn"),text:d.notice_tts_ready?t.ttsReady:t.ttsUnavailable})),...fields(["tts","player"]),inputField(t.ttsLanguage,language),element("p",{class:"muted hint",text:t.noticeDesc}),notice,element("button",{disabled:this.loading,onclick:()=>this.perform("notice",{message:this.noticeText},t.sent),text:t.send}))));
  }
}
if(!customElements.get("facet-manager-panel"))customElements.define("facet-manager-panel",FacetManagerPanel);
