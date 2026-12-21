document.addEventListener('DOMContentLoaded', function () {
  var amount = document.getElementById('amount');
  var rate = document.getElementById('rate');
  var mode = document.getElementById('mode');
  var out = document.getElementById('out');
  function num(el) { var v = parseFloat(el.value); return isFinite(v) && v >= 0 ? v : 0; }
  function render() {
    var a = num(amount), r = num(rate) / 100, net, vat, gross;
    if (mode.value === 'gross') { gross = a; net = a / (1 + r); vat = gross - net; }
    else { net = a; vat = a * r; gross = a + vat; }
    var t = window.MT;
    out.innerHTML =
      '<div class="big">' + t.money(gross) + '</div>' +
      '<div class="row"><span>' + t.t('الإجمالي بعد الضريبة', 'Total incl. VAT') + '</span><span>' + t.money(gross) + '</span></div>' +
      '<div class="row"><span>' + t.t('قيمة الضريبة', 'VAT amount') + '</span><span>' + t.money(vat) + '</span></div>' +
      '<div class="row"><span>' + t.t('الصافي قبل الضريبة', 'Net before VAT') + '</span><span>' + t.money(net) + '</span></div>' +
      '<div class="row"><span>' + t.t('النسبة المستخدمة', 'Rate used') + '</span><span>' + t.fmt(num(rate), 2) + '%</span></div>';
  }
  ['input', 'change'].forEach(function (ev) {
    amount.addEventListener(ev, render);
    rate.addEventListener(ev, render);
    mode.addEventListener(ev, render);
  });
  document.getElementById('go').addEventListener('click', render);
  window.addEventListener('langchange', render);
  render();
});
