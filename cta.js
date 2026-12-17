(function(){
  var WA = "https://wa.me/201016268490?text=%D8%B9%D8%A7%D9%8A%D8%B2+%D8%A3%D8%B9%D8%B1%D9%81+%D8%A3%D9%83%D8%AA%D8%B1+%D8%B9%D9%86+%D8%AE%D8%AF%D9%85%D8%A9+%D9%83%D8%AA%D8%A7%D9%84%D9%88%D8%AC+%D8%A7%D9%84%D9%85%D9%86%D8%AA%D8%AC%D8%A7%D8%AA";
  var MAIL = "mailto:studiobela.eg.work@gmail.com";
  function card(){
    var d = document.createElement('div');
    d.dir = 'rtl';
    d.style.cssText = 'max-width:920px;margin:28px auto;padding:22px 20px;border-radius:18px;background:#0f2d24;color:#fff;text-align:center;font-family:inherit;box-shadow:0 10px 28px rgba(15,45,36,.18)';
    d.innerHTML = '<p style="margin:0 0 6px;font-size:19px;font-weight:700">عايز تبدأ؟ ابعتلنا على واتساب</p>'
      + '<p style="margin:0 0 16px;font-size:14px;color:#c8d8d2">اكتبلنا محتاج إيه وهنرد عليك في نفس اليوم.</p>'
      + '<a href="' + WA + '" target="_blank" rel="noopener" style="display:inline-block;padding:12px 22px;margin:4px;border-radius:999px;background:#25d366;color:#06301b;font-weight:700;text-decoration:none">ابدأ محادثة على واتساب</a>'
      + '<a href="' + MAIL + '" style="display:inline-block;padding:12px 22px;margin:4px;border-radius:999px;background:#ffffff;color:#0f2d24;font-weight:700;text-decoration:none">ابعت بريد</a>';
    return d;
  }
  function place(){
    if (document.getElementById('cta-wa-top')) return;
    var hero = document.querySelector('h1');
    var top = card(); top.id = 'cta-wa-top';
    if (hero && hero.parentNode) { hero.parentNode.insertBefore(top, hero.nextElementSibling); }
    else { document.body.insertBefore(top, document.body.firstChild); }
    var bottom = card(); bottom.id = 'cta-wa-bottom'; bottom.style.marginTop = '44px';
    document.body.appendChild(bottom);
  }
  if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', place); } else { place(); }
})();
