/* صندوق الأدوات — مبدّل اللغة / language switch (AR/EN), no network, no storage beyond localStorage */
(function(){
  var KEY='adawat.lang';
  function lang(){
    try{ var v=localStorage.getItem(KEY); if(v==='ar'||v==='en') return v; }catch(e){}
    return 'ar';
  }
  function t(ar,en){ return lang()==='en' ? en : ar; }
  function apply(l){
    document.documentElement.lang = l;
    document.documentElement.dir = (l==='en') ? 'ltr' : 'rtl';
    Array.prototype.forEach.call(document.querySelectorAll('[data-ar]'), function(el){
      var v = (l==='en') ? el.getAttribute('data-en') : el.getAttribute('data-ar');
      if (v !== null) el.textContent = v;
    });
    Array.prototype.forEach.call(document.querySelectorAll('[data-ar-ph]'), function(el){
      var v = (l==='en') ? el.getAttribute('data-en-ph') : el.getAttribute('data-ar-ph');
      if (v !== null) el.setAttribute('placeholder', v);
    });
    Array.prototype.forEach.call(document.querySelectorAll('[data-ar-title]'), function(el){
      var v = (l==='en') ? el.getAttribute('data-en-title') : el.getAttribute('data-ar-title');
      if (v !== null) el.setAttribute('title', v);
    });
    var body = document.body;
    if (body && body.hasAttribute('data-title-ar')){
      document.title = (l==='en') ? body.getAttribute('data-title-en') : body.getAttribute('data-title-ar');
    }
    Array.prototype.forEach.call(document.querySelectorAll('[data-lang]'), function(b){
      b.classList.toggle('on', b.getAttribute('data-lang') === l);
    });
    try{ window.dispatchEvent(new CustomEvent('langchange',{detail:{lang:l}})); }catch(e){}
  }
  function set(l){
    try{ localStorage.setItem(KEY,l); }catch(e){}
    apply(l);
  }
  window.ADW = { lang: lang, t: t, setLang: set, apply: apply };
  document.addEventListener('DOMContentLoaded', function(){
    apply(lang());
    Array.prototype.forEach.call(document.querySelectorAll('[data-lang]'), function(b){
      b.addEventListener('click', function(){ set(b.getAttribute('data-lang')); });
    });
  });
})();
