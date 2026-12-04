"""Invented names for scenario projects. Every person, company, vendor and URL here is fictional;
hosts use the reserved `.example` TLD."""

FIRST = [
    "Ada", "Aiko", "Amara", "Anders", "Arjun", "Bea", "Bilal", "Camila", "Chidi", "Dara", "Dmitri", "Elif", "Emeka",
    "Esme", "Farid", "Fiona", "Gabriel", "Greta", "Hamid", "Ines", "Isak", "Jalen", "Jin", "Joon", "Kaia", "Kofi",
    "Lars", "Leila", "Lucia", "Malik", "Marta", "Mateo", "Nadia", "Nikhil", "Noor", "Olu", "Oren", "Paulo", "Rafael",
    "Rania", "Ravi", "Rhea", "Sana", "Sefa", "Soren", "Tariq", "Thandi", "Uma", "Valentina", "Wen", "Yara", "Yusuf",
    "Zara", "Zeynep",
]
LAST = [
    "Abara", "Adeyemi", "Alvarez", "Andersen", "Banerjee", "Bianchi", "Brandt", "Castro", "Chen", "Dalton",
    "Diallo", "Eriksen", "Farouk", "Fontaine", "Garza", "Haddad", "Halvorsen", "Ito", "Jovanovic", "Kamau", "Kaur",
    "Kowalski", "Lindgren", "Mahlaba", "Marchetti", "Mensah", "Moreau", "Nakamura", "Novak", "Obi", "Okafor",
    "Park", "Petrov", "Quintero", "Rahman", "Reyes", "Sandoval", "Silva", "Sorensen", "Takahashi", "Tran",
    "Varga", "Velasquez", "Wojcik", "Yilmaz", "Zielinski",
]

# (project codename, Jira key)
CODENAMES = [
    ("Borealis", "BOR"), ("Cinder", "CIN"), ("Driftwood", "DRF"), ("Ember", "EMB"), ("Fjord", "FJD"),
    ("Granite", "GRN"), ("Halcyon", "HAL"), ("Ironbark", "IRB"), ("Juniper", "JUN"), ("Kestrel", "KES"),
    ("Lantern", "LAN"), ("Meridian", "MER"), ("Nimbus", "NIM"), ("Obsidian", "OBS"), ("Pinnacle", "PIN"),
    ("Quasar", "QSR"), ("Rookery", "ROK"), ("Saltmarsh", "SLT"), ("Tundra", "TUN"), ("Umber", "UMB"),
    ("Vireo", "VIR"), ("Wildfern", "WLD"), ("Yarrow", "YAR"), ("Zephyr", "ZEP"),
]
COMPANIES = [
    "Fernmoss Labs", "Quillfeather", "Brackenridge Software", "Copperline", "Tidewater Systems", "Mossgiel",
    "Northgate Apps", "Lowmeadow", "Pebblecrest", "Saffron Works", "Harrowgate Digital", "Starling & Vale",
]
OTHER_TEAMS = ["ledger", "platform", "security", "data platform", "identity", "infra", "mobile platform", "billing"]
# (vendor, what we need from them)
VENDORS = [
    ("Velloria Payments", "sandbox credentials"), ("Corvant Maps", "a production API key"),
    ("Brightquay Tax", "the updated rate-table API"), ("Oaksend Mail", "domain verification"),
    ("Lumafax Identity", "SAML metadata for the test tenant"), ("Parcelwise", "label-printing API access"),
    ("Quorra SMS", "a short-code approval"), ("Tessaly Analytics", "a schema export"),
]

# Work domains: epic title and its ticket titles (more than any epic needs, so mixes vary).
DOMAINS: list[tuple[str, list[str]]] = [
    ("Billing portal", ["Invoice list page", "Invoice detail view", "Payment method form", "Billing address validation",
                        "Proration preview", "Plan change flow", "Billing emails", "Tax line items", "Receipt download",
                        "Billing audit trail", "Dunning reminders", "Billing settings permissions"]),
    ("Audit logging", ["Audit event schema", "Audit writer library", "Admin audit log view", "Log retention job",
                       "Audit export to CSV", "Tamper-evident hashing", "Audit search filters", "Audit API endpoint",
                       "Sensitive field redaction", "Audit alerting hooks", "Audit log docs"]),
    ("Mobile checkout", ["Cart summary screen", "Saved cards", "Express pay button", "Checkout error states",
                         "Order confirmation screen", "Address autofill", "Promo code entry", "Checkout analytics",
                         "Payment retry flow", "Checkout accessibility pass", "Checkout load test"]),
    ("Data export API", ["Export job model", "Export scheduler", "CSV writer", "Parquet writer", "Export status endpoint",
                         "Signed download links", "Export size limits", "Export retries", "Export docs",
                         "Export permissions", "Export cleanup job"]),
    ("SSO integration", ["SAML assertion parser", "OIDC login flow", "SSO settings page", "Just-in-time provisioning",
                         "Domain verification", "SSO session timeouts", "SSO error pages", "SCIM user sync",
                         "SSO audit events", "SSO admin docs", "SSO login metrics"]),
    ("Usage metering", ["Metering event schema", "Usage collector", "Hourly rollups", "Usage API endpoint",
                        "Usage dashboard chart", "Overage alerts", "Metering backfill", "Usage export",
                        "Meter reconciliation", "Metering docs", "Usage limits config"]),
    ("Feature flags service", ["Flag storage model", "Flag evaluation SDK", "Targeting rules", "Flag admin UI",
                               "Percentage rollouts", "Flag audit history", "Stale flag report", "Flag caching",
                               "Kill switch endpoint", "Flag SDK docs", "Flag metrics"]),
    ("Partner webhooks", ["Webhook subscription model", "Delivery worker", "Signature headers", "Retry with backoff",
                          "Webhook logs UI", "Endpoint verification", "Event catalog", "Webhook replay",
                          "Rate limits per partner", "Webhook docs", "Delivery metrics"]),
    ("Invoice PDFs", ["PDF template engine", "Invoice layout", "Line item tables", "Localized currency formats",
                      "PDF storage", "Regenerate on edit", "Email attachment", "PDF accessibility tags",
                      "Batch generation job", "PDF snapshot tests", "Branding options"]),
    ("Fraud scoring", ["Scoring feature pipeline", "Rules engine", "Score API endpoint", "Manual review queue",
                       "Review decision UI", "Velocity checks", "Device fingerprinting", "Score explanations",
                       "Fraud dashboard", "Model threshold config", "Fraud alerts"]),
    ("Inventory sync", ["Sync job skeleton", "SKU mapping table", "Delta detection", "Conflict resolution rules",
                        "Sync status page", "Low stock alerts", "Bulk import", "Sync retries", "Sync metrics",
                        "Warehouse adapter", "Sync docs"]),
    ("Customer health dashboard", ["Health score model", "Score calculation job", "Account list view",
                                   "Health trend chart", "Churn risk flags", "CSM notes panel", "Dashboard filters",
                                   "Score explanations", "Weekly health email", "Dashboard permissions",
                                   "Dashboard performance"]),
    ("Rate limiter", ["Token bucket core", "Redis backend", "Per-tenant limits", "Limit headers",
                      "Burst configuration", "Limiter metrics", "Admin overrides", "Limiter load test",
                      "Graceful degradation", "Limiter docs", "Limit breach alerts"]),
    ("Image pipeline", ["Upload endpoint", "Resize workers", "WebP conversion", "CDN cache headers",
                        "EXIF stripping", "Thumbnail presets", "Pipeline retries", "Moderation hook",
                        "Pipeline metrics", "Storage lifecycle rules", "Image API docs"]),
    ("Calendar sync", ["Calendar OAuth flow", "Event import", "Two-way sync", "Recurring events",
                       "Time zone handling", "Sync conflict UI", "Webhook subscriptions", "Sync backoff",
                       "Calendar settings page", "Sync metrics", "Calendar docs"]),
    ("Access reviews", ["Review campaign model", "Reviewer assignment", "Review UI", "Bulk approve and revoke",
                        "Reminder emails", "Review evidence export", "Escalation rules", "Review history",
                        "Access review API", "Campaign scheduling", "Review docs"]),
    ("Shipping labels", ["Carrier rate quotes", "Label purchase flow", "Label PDF rendering", "Address validation",
                         "Return labels", "Tracking webhooks", "Label voiding", "Bulk label printing",
                         "Shipping settings", "Label metrics", "Shipping docs"]),
    ("Loyalty points", ["Points ledger model", "Earn rules", "Redeem at checkout", "Points balance widget",
                        "Points expiry job", "Tier calculation", "Loyalty emails", "Admin adjustments",
                        "Loyalty reporting", "Fraud limits on redemption", "Loyalty docs"]),
    ("Support chat widget", ["Widget embed script", "Chat transport", "Agent console", "Canned replies",
                             "Offline message form", "Chat transcripts", "File attachments", "Typing indicators",
                             "Chat routing rules", "Widget theming", "Chat analytics"]),
    ("Tax calculation", ["Tax rate lookup", "Tax-inclusive pricing", "Exemption certificates", "Tax on invoices",
                         "Regional rules", "Tax report export", "Rate caching", "Tax API endpoint",
                         "Tax rounding rules", "Tax settings page", "Tax docs"]),
    ("Search filters", ["Filter facets API", "Price range filter", "Category tree filter", "Filter chips UI",
                        "Saved filters", "Filter URL state", "Facet counts", "Filter analytics",
                        "Filter performance", "Mobile filter drawer", "Filter docs"]),
    ("Team workspaces", ["Workspace model", "Workspace switcher", "Member invites", "Workspace roles",
                         "Workspace settings", "Workspace billing link", "Data isolation checks",
                         "Workspace deletion", "Workspace audit events", "Workspace limits", "Workspace docs"]),
]

INTERRUPTS = [
    "Incident follow-up: checkout timeouts", "Escalation: enterprise customer data fix",
    "Incident follow-up: stuck queue consumers", "Hotfix: login redirect loop", "Escalation: billing discrepancy",
    "Incident follow-up: cache stampede", "Hotfix: broken CSV export", "Security patch: dependency CVE",
]
