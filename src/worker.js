// HD Events website. Static pages come from ./public; this worker only adds /api/reviews, which
// returns the business's Google star rating and its Google Maps link from the Google Places API (New).
//
// Settings (Cloudflare › Workers & Pages › this worker › Settings › Variables and secrets):
//   GOOGLE_PLACES_KEY  (secret)  API key with "Places API (New)" enabled
//   GOOGLE_PLACE_ID    (optional) the Google place ID; if missing it is found by name and phone number
// Responses are cached for 12 hours, which keeps usage well inside Google's free monthly allowance.

const NAME = 'HD Events';
const PHONE = '+44 7487 650010';
const CACHE_HOURS = 12;

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname === '/api/reviews') return reviews(request, env, ctx);
    return env.ASSETS.fetch(request);
  },
};

const json = (data, status = 200, maxAge = 0) => new Response(JSON.stringify(data), {
  status,
  headers: {'content-type': 'application/json;charset=utf-8', 'cache-control': maxAge ? `public, max-age=${maxAge}` : 'no-store', 'x-content-type-options': 'nosniff'},
});

async function google(path, env, fields, init = {}) {
  const res = await fetch('https://places.googleapis.com/v1/' + path, {
    ...init,
    headers: {'X-Goog-Api-Key': env.GOOGLE_PLACES_KEY, 'X-Goog-FieldMask': fields, 'content-type': 'application/json', ...(init.headers || {})},
  });
  if (!res.ok) throw new Error('Google Places ' + res.status);
  return res.json();
}

const digits = (s) => String(s || '').replace(/\D/g, '');

// Find our listing: search the name and keep the result with our phone number.
async function placeId(env) {
  if (env.GOOGLE_PLACE_ID) return env.GOOGLE_PLACE_ID;
  const found = await google('places:searchText', env, 'places.id,places.internationalPhoneNumber,places.displayName',
    {method: 'POST', body: JSON.stringify({textQuery: NAME, regionCode: 'GB', languageCode: 'en-GB'})});
  const match = (found.places || []).find((p) => digits(p.internationalPhoneNumber) === digits(PHONE));
  if (!match) throw new Error('Listing not found');
  return match.id;
}

export function shape(place) {
  return {rating: Number(place.rating) || 0, count: Number(place.userRatingCount) || 0, url: place.googleMapsUri || ''};
}

async function reviews(request, env, ctx) {
  if (!env.GOOGLE_PLACES_KEY) return json({configured: false}, 200, 300);
  const cache = caches.default;
  const key = new Request(new URL('/api/reviews?v=1', request.url).toString());
  const hit = await cache.match(key);
  if (hit) return hit;
  try {
    const id = await placeId(env);
    const place = await google('places/' + encodeURIComponent(id) + '?languageCode=en-GB&regionCode=GB', env, 'rating,userRatingCount,googleMapsUri');
    const res = json({configured: true, ...shape(place)}, 200, CACHE_HOURS * 3600);
    ctx.waitUntil(cache.put(key, res.clone()));
    return res;
  } catch (err) {
    return json({configured: true, error: String(err.message || err)}, 200, 300);
  }
}
