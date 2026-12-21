document.addEventListener('DOMContentLoaded', function () {
  var ids = ['sell', 'cost', 'ship', 'ads', 'fee', 'returns'];
  var el = {};
  ids.forEach(function (id) { el[id] = document.getElementById(id); });
  var out = document.getElementById('out');
  function num(id) { var v = parseFloat(el[id].value); return isFinite(v) && v >= 0 ? v : 0; }
  function render() {
    var sell = num('sell'), cost = num('cost'), ship = num('ship'), ads = num('ads');
    var fee = sell * num('fee') / 100;
    var retLoss = (cost + ship) * num('returns') / 100;
    var total = cost + ship + fee + ads + retLoss;
    var profit = sell - total;
    var margin = sell > 0 ? (profit / sell) * 100 : 0;
    var maxAds = sell - cost - ship - fee - retLoss;
    var minRoas = maxAds > 0 ? sell / maxAds : 0;
    var t = window.MT;
    var sign = profit < 0 ? '-' : '';
    out.innerHTML =
      '<div class="big">' + sign + t.money(Math.abs(profit)) + '</div>' +
      '<div class="row"><span>' + t.t('صافي الربح للطلب', 'Net profit per order') + '</span><span>' + sign + t.money(Math.abs(profit)) + '</span></div>' +
      '<div class="row"><span>' + t.t('هامش الربح', 'Profit margin') + '</span><span>' + t.fmt(margin, 1) + '%</span></div>' +
      '<div class="row"><span>' + t.t('إجمالي التكلفة', 'Total cost') + '</span><span>' + t.money(total) + '</span></div>' +
      '<div class="row"><span>' + t.t('أقصى إعلان للطلب من غير خسارة', 'Most you can spend on ads per order') + '</span><span>' + t.money(Math.max(maxAds, 0)) + '</span></div>' +
      '<div class="row"><span>' + t.t('أقل ROAS مقبول', 'Lowest break-even ROAS') + '</span><span>' + (minRoas > 0 ? t.fmt(minRoas, 2) : '—') + '</span></div>' +
      '<div class="row"><span>' + t.t('عمولة الدفع', 'Payment fee') + '</span><span>' + t.money(fee) + '</span></div>';
  }
  ids.forEach(function (id) {
    el[id].addEventListener('input', render);
    el[id].addEventListener('change', render);
  });
  document.getElementById('go').addEventListener('click', render);
  window.addEventListener('langchange', render);
  render();
});
