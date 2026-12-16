// Google reviews badge in the home page hero: the Google logo and five stars, filled to the real
// Google rating, linking to the reviews on Google. Hidden unless /api/reviews returns a rating.
(function () {
  const badge = document.getElementById("gBadge");
  if (!badge) return;
  fetch("/api/reviews", { headers: { accept: "application/json" } })
    .then((r) => (r.ok ? r.json() : null))
    .then((d) => {
      if (!d || !d.configured || d.error || !(d.rating > 0) || !(d.count > 0)) return;
      const pct = Math.max(0, Math.min(100, (d.rating / 5) * 100));
      badge.querySelector(".g-badge-stars").innerHTML = `<span class="g-stars" role="img" aria-label="Rated ${d.rating.toFixed(1)} out of 5 on Google"><span class="g-stars-fill" style="width:${pct}%"></span></span>`;
      if (/^https:\/\//.test(d.url || "")) badge.href = d.url;
      badge.hidden = false;
    })
    .catch(() => {});
})();
