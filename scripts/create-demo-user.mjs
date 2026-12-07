// Creates the shared demo account in a Supabase project through the Admin API.
// Run it on your own machine with the service-role key; never ship that key to the browser.
//
//   SUPABASE_URL=https://<project>.supabase.co \
//   SUPABASE_SERVICE_ROLE_KEY=<service-role-key> \
//   node scripts/create-demo-user.mjs
//
// Optional: DEMO_EMAIL (default requester@example.com), DEMO_PASSWORD (default Demo@2027),
// DEMO_NAME (default Requester). The login form requires an email address, so "requester"
// is used as the local part of the email.

const baseUrl = process.env.SUPABASE_URL?.replace(/\/$/, "");
const serviceKey = process.env.SUPABASE_SERVICE_ROLE_KEY;
const email = process.env.DEMO_EMAIL ?? "requester@example.com";
const password = process.env.DEMO_PASSWORD ?? "Demo@2027";
const fullName = process.env.DEMO_NAME ?? "Requester";

if (!baseUrl || !serviceKey) {
  console.error("Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY before running this script.");
  process.exit(1);
}

const response = await fetch(`${baseUrl}/auth/v1/admin/users`, {
  method: "POST",
  headers: {
    apikey: serviceKey,
    authorization: `Bearer ${serviceKey}`,
    "content-type": "application/json",
  },
  body: JSON.stringify({
    email,
    password,
    email_confirm: true,
    user_metadata: { full_name: fullName },
  }),
});

const body = await response.json().catch(() => ({}));

if (response.ok) {
  console.log(`Created ${email} (id ${body.id}).`);
} else if (response.status === 422 && /already|exists/i.test(JSON.stringify(body))) {
  console.log(`${email} already exists; the existing account was left unchanged.`);
} else {
  console.error(`Failed to create ${email} (HTTP ${response.status}):`, body);
  process.exit(1);
}
