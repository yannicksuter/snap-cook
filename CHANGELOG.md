# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Three version planes are tracked independently — see `AGENTS.md`:

| Plane | Where | Meaning |
|---|---|---|
| Release | git tags, image tag | SemVer of the deployable |
| Library | `snapcook_core.LIB_VERSION` | SemVer of the core package |
| **Format** | `snapcook_core.FORMAT_VERSION` | The on-disk / hash contract |

A `FORMAT_VERSION` bump is the most expensive change this project can make: it
invalidates stored content hashes. Any release containing one is a **breaking
change** and says so explicitly here.

## [Unreleased]

## [0.11.1] - 2026-12-07

### Fixed

- A recipe added from a long link saves. A link with an ad's tracking on it
  (`?gclid=…`) ran past 200 characters, and saving the draft ended in a server
  error. A save that fails no longer leaves a hidden copy of the recipe behind.
- The container's health check answers "healthy" again. It asked as
  `127.0.0.1`, which the server turned away, and filled the log with an error
  every 30 seconds.

## [0.11.0] - 2026-12-04

### Changed

- Everyone signed in adds photos to a recipe's log and sees it, not only those
  who may cook. Under each photo in a recipe's log stand the day and who cooked
  it ("3 Dec · AM"), so the last time anyone made it comes first.

### Added

- On a phone or a tablet, **Photo** offers the camera first, for the dish on
  the table, and the photos already taken second. A computer opens the file
  picker, as before.
- The footer names the release that is on: `snap-cook v0.11.0 · <commit>`.

## [0.10.0] - 2026-12-04

### Added

- Photos of dishes as they came out: a recipe's log. **Photo**, at the top of a
  recipe, adds one from the phone's camera or its photos; it is filed under the
  day it was taken. A recipe shows its photos under its header, Home the newest
  ones and each recipe's newest as its picture, and **All photos** every one,
  by month. A tap shows a photo full screen; whoever added it can delete it.
  Only those who may cook see them: they are the family's own.
- Photos are kept in `/data/gallery`, a folder per year and month, smaller and
  without the location a phone writes into them.

## [0.9.1] - 2026-11-21

### Fixed

- A timer's alarm is heard on a phone: on an iPhone even with the silent switch
  on, and after the browser paused the page's sound. It rings louder, two tones
  four times over, again every few seconds until tapped.

## [0.9.0] - 2026-11-21

### Changed

- Every recipe is open to read, to everyone, signed in or not; only the
  person who added it may change or delete it. A recipe marked private before
  is open too: the one access rule (`catalog.access`) no longer looks at it.
- A "Save time" tip stands in the step it starts at, below its times, instead
  of above all the steps.

### Added

- A recipe whose source lists its ingredients in parts ("Für den Teig", "Für
  die Füllung", "Für den Guss") keeps them: the ingredients and the steps stand
  under the same headings. Imports keep the parts from now on; an older recipe
  gets them by reading it again from its original (`/admin`, Rezepte), or by
  adding `= Teig` lines in its text. A new optional `section` on each step;
  recipes without parts keep their hashes (`RECIPE_SPEC.md` §6).
- An import groups the steps into parts by the components the dish is made of
  (a dough, a filling, a glaze), never a part per step, merging headings the
  source makes finer than that. A dish of one component has no parts.
- A step's time is a timer: a tap counts it down on the pill, another pauses
  it, and the cross stops it. At the end it beeps and, on a phone, buzzes.
  Timers keep running through a change of servings or a reload, several at
  once, and the screen stays on while one runs.

## [0.8.1] - 2026-11-21

### Changed

- The chart grows downwards instead of sideways. A step's ingredients stand on
  one card, a line each, instead of a shape each side by side, and the branches
  keep close together with straight lines. A cinnamon-roll chart is half as
  wide as before, so a phone shows it at a readable size.

## [0.8.0] - 2026-11-21

### Added

- Anyone can read the shared recipes, without an account. Signing in is for
  keeping one's settings and for cooking.
- Sign in with Google, or with an email address and a password of at least 12
  characters. An address counts once it is confirmed (by Google, or by the link
  in a mail); until then the account reads as anyone does.
- New accounts read; adding, changing, deleting and translating recipes, which
  spends API credit, needs an admin to switch **May cook** on. Admins are the
  confirmed addresses in `SNAPCOOK_ADMIN_EMAILS`.
- `/admin`, in the site's own look: everyone with an account, their last
  sign-in and the cook switch; deleting an account; every recipe, each of which
  can be read again from its kept original; and an archive of the recipes of
  deleted accounts, to give them to someone else.
- Every recipe keeps the original it was read from, in a folder of its own:
  the photos and PDFs, the pasted text, and the page as it was fetched, so
  reading it again does not depend on a link that may be gone. The folder can
  be a share of its own, mounted at `/sources`.
- The owner can delete a recipe, at the end of its edit page, after a second
  tap to confirm. It disappears for everyone it was shared with. On the server
  it moves to a trash folder with its original and can be brought back
  (`docs/runbooks/restore-a-recipe.md`).

### Changed

- People appear by two or three initials taken from their address (YS for
  yannick.suter@…). No page shows an address; `/admin` shows it masked. A
  person's id, and so the author of their recipe versions, is a keyed hash of
  the address, never a name or the address itself.
- Django's generic admin is gone; `/admin` is snap-cook's own.
- A new recipe page, with nothing taken away: a line on who added it and from
  where over the title, the times and oven settings beside it, the ingredients
  in a card to tick off while cooking (the ticks survive a change of servings),
  and numbered steps. On a wide screen the ingredients stay in view beside the
  steps. The site is set on a warm off-white, with white cards.
- A calmer add page: the same five ways to add a recipe, with fewer boxes.
- Updates: django-allauth 65.22.1 (security fixes), gunicorn 27 (stricter HTTP
  parsing), pydantic 2.14, and the CI actions on Node 24.

### Notes

- Set `SNAPCOOK_ADMIN_EMAILS` to reach `/admin`, and the `SNAPCOOK_SMTP_*`
  variables to offer password accounts ([install](docs/install.md#mail)).
  Mounting `/sources` is optional; on the next start the originals move there.
- Accounts that existed before keep cooking. Their usernames become ids on the
  first start, and their older recipe versions still find them.
- Rolling back to 0.7.0 works for reading and Google sign-in, but password
  accounts cannot sign in there, and a full reindex there would leave out
  recipes not changed since this update.

## [0.7.0] - 2026-11-19

### Added

- The top of a recipe says how long it takes: ready in, hands-on, cooking and
  resting time, as the source states them, which the importer now reads.
  Without a stated total, the timers along the longest chain of steps give a
  lower bound, shown as "takes at least".
- Every oven setting has its own symbol, drawn like an oven's dial, on the
  recipe, on its steps and in the chart. New settings: hot air (Heissluft, no
  longer counted as fan), fan with bottom heat, fan with top and bottom heat,
  and fan grill.

### Changed

- The chart keeps the steps' order from left to right, with softly rounded
  lines.
- Volumes stay in the recipe's own unit while they read well: 2 dl stays 2 dl,
  2 EL stays 2 EL, 0.5 l stays 0.5 l. A recipe written in ml stays in ml.

### Notes

- A recipe that has times or one of the new oven settings cannot be opened by
  0.6.0 or older.

## [0.6.0] - 2026-11-18

### Added

- The owner can edit a recipe: its name, description, servings and text, with
  a preview. Saving makes a new version, so nothing earlier is lost, and keeps
  the translations of everything that did not change.
- Search finds a recipe by its ingredients too, in every language the app
  knows them in: "sugar" finds a recipe with "Zucker". Existing recipes are
  indexed when the update starts.

### Changed

- Changing the servings no longer fills the page with technical warnings. One
  plain note says that times and oven temperatures stay as in the recipe.
  Notes about units that cannot be converted appear only in cups and ounces.

## [0.5.0] - 2026-11-17

### Added

- A recipe shown in another language is translated as a whole: its name,
  description, steps and notes, and the ingredient names and units the
  ingredient registry does not know. The first time, the worker translates it
  (usually under a minute) and the page updates by itself; after that it opens
  translated. Editing a step makes only that step's translation stale.
- A temperature keeps the oven setting it is for. A recipe that gives 175 °C top
  and bottom heat and 155 °C fan shows both, labelled in the reader's language
  ("Ober-/Unterhitze", "Umluft"), in the step and on its chips. The importer
  writes it as `^fan{155%C}`.
- Every recipe ends with its chart, "At a glance": numbered steps with their
  times and oven settings, the ingredients with their amounts flowing in, and
  the finished dish last. It opens full screen, where it pans and zooms, and
  prints on a page of its own.
- The ops API can show every import, to check the importer against its sources:
  the uploaded file itself, the model's reading as it came back, the draft as
  checked, what it left out, and the recipe as stored now
  (`/ops/api/imports`, `/ops/api/recipes/{slug}`).

### Changed

- The ops API answers only the LAN or a VPN. It refuses any request that came
  through a tunnel or reverse proxy, or from a public address, even with the
  token, so it can be switched on where the site runs through Cloudflare.

- The "More" section is gone. Language and units come from your settings;
  a recipe in another language is translated for you. The plain-text view is
  gone too.
- The chart no longer shows English placeholders ("combine", "step 2") in a
  recipe without verbs, which is every imported one.

### Fixed

- A word written in front of a temperature, such as `^Umluft{155%C}`, was
  silently dropped. A word that names no oven setting now stays in the text.

### Notes

- A recipe that has an oven setting, or has been translated, cannot be opened by
  0.4.0 or older. Rolling back past this release needs the `/data` backup from
  before it.

## [0.4.0] - 2026-11-17

### Added

- On a computer, "Add a recipe" reads whatever you paste with Ctrl+V (⌘V on a
  Mac): a whole web page or PDF copied with Ctrl+A and Ctrl+C, a link, or a
  copied image. A PDF or a photo can also be dropped onto the page.

### Changed

- A PDF can be up to 32 MB, so a web page printed to PDF fits. Photos stay at
  7 MB each, and all files together can be at most 50 MB.
- Pasted text can be up to 200,000 characters, enough for a page with its
  comments. A longer paste gets a message saying to copy only the recipe,
  instead of a technical error.

## [0.3.0] - 2026-11-16

### Changed

- The image runs as one container by default: the site, the worker and,
  without `POSTGRES_HOST`, its own PostgreSQL 17, with its data in
  `/data/postgres` and reachable only through a socket. Unraid needs one
  container and one folder (`docs/install.md`). The image without arguments
  now starts as `all`, not `web`; Compose keeps the separate database and
  names `web` and `worker` explicitly.
- The image is based on Debian 13 (trixie) by name, which fixes the Postgres
  major version.

## [0.2.0] - 2026-11-16

### Added — adding a recipe from a photo, a link or text

- "Add a recipe" takes a photo of a cookbook page, photos or a PDF, a link or
  pasted text. The worker reads it with Claude (`SNAPCOOK_LLM_API_KEY`) and
  keeps only the recipe; the reader answers open questions, checks the draft
  and saves it, private. Drafts wait on Home.
- Links are fetched from the public internet only, never from the server's own
  network.

### Added — reading pages for the phone, in English and German

- The recipe list and the recipe page are rebuilt for reading on a phone: dark
  text on white, 18 px and larger type in Atkinson Hyperlegible Next, amounts
  before ingredient names, and a servings stepper in place of `½× 1× 2× 3×`.
  Hints say which steps build on earlier ones and which can be done side by
  side, from the new `RenderedStep.after` and `RenderModel.side_by_side` in
  core.
- The recipe list has a search for words in titles and descriptions.
- The interface speaks English and German. A settings page (`/settings/`)
  stores language and units once per person; without saved settings the
  browser's language applies, and recipes open in the same language.

### Changed

- GitHub releases are titled `v<version> – <pull request title>`, also
  when published by hand.

### Fixed

- Product API tokens whose secret contains `_`, about half of all tokens
  issued, were rejected: the token was split at every `_`.

## [0.1.0] - 2026-11-16

### Added — the published image

- CI publishes the image as `ghcr.io/yannicksuter/snap-cook` for Unraid and
  Docker Compose: release pull requests into `stable` publish test images, and
  merging tags `v<version>`, `stable` and `latest` and publishes the GitHub
  release (`docs/runbooks/release.md`). `docs/install.md` covers installing.
- `scripts/test-container.py`, run by the new `image` check: Postgres, `web`
  and `worker` on a network with no route out, covering migrations, `/up`,
  static files, the worker cluster, the shared store and clean shutdown.
- The image has a `HEALTHCHECK`, runs `docker exec … python manage.py` from the
  app directory, runs a command given in place of a role (`docker compose run
  --rm web python manage.py migrate`), and defaults to `DJANGO_DEBUG=0`.

### Fixed

- The image no longer needs the internet to start. `uv run` re-synced the
  environment on every start and fetched hatchling from PyPI; the image now
  runs its virtualenv directly, and no longer ships the dev dependencies.

### Added — Milestone 1, the vertical slice

The thesis test: one recipe, rendered three ways, in two languages and two unit
systems. `FORMAT_VERSION` stays at `1` — this milestone adds schema *breadth*
under the existing canonical form, not a new wire contract.

- **Schema**: the recipe graph (`FoodState`, `Action`, prose `TextTemplate`
  chunks incl. `@&{}` state consumption), quantities
  (`Scalar | Range | Count | Approx` with scaling policy), ingredients, cookware,
  localised text with per-string staleness, provenance. Graph invariants
  (acyclic, single-writer outputs, no dangling refs) are enforced at
  construction, so an invalid graph is unhashable.
- **Units**: a Pint registry with `non_int_type=Decimal` and locale-qualified
  cups; density-aware volume↔mass conversion that **raises rather than guessing**;
  exact scaling separated from display rounding (fraction ladders, metric bands).
- **Rendering**: one `RenderModel`, three pure renderers (text, Mermaid, print);
  deterministic Kahn toposort; golden files for the declared matrix.
- **Store**: content-addressed, git-shaped version store (memory + filesystem)
  with the no-op commit rule and `recipe.json` / `recipe.cook` / `README.md`
  projections of HEAD.
- **Authoring**: a Cooklang-flavoured parser and printer, gated on round-trip
  idempotence (`print(parse(T)) == T`).
- **Corpus**: six recipes, `001-boiled-egg` … `006-roesti`, from a degenerate
  linear list up to a branching bilingual graph.
- **Web**: `reindex` now projects the store into `catalog` (byte-identical
  rebuild, asserted by a test); a `seed_corpus` command; a recipe detail view
  with HTMX language / unit / scale toggles and an inline flowchart.

### Added — Milestone 0, the skeleton
- Repository skeleton: uv workspace, Ruff, tiered pytest configuration
- `snapcook-core`: canonical encoding and content/version hashing
  (`FORMAT_VERSION = 1`), prefixed ULID identifiers, error tree
- 19 frozen cross-language hash vectors, run as their own `contract` CI job
- AST-enforced rule that `snapcook-core` never imports Django
- Django project: flat settings, Google SSO via allauth, `LoginRequiredMiddleware`,
  `/up` health probe, build-commit footer
- `catalog` projection with `visible_recipes()` as the single authorization
  funnel, and a `reindex` command
- Per-user Personal Access Tokens for the product API
- Two feature-flagged API surfaces: `/api/v1/` and `/ops/api/`, with boot-time
  refusal on a weak ops token
- Docker: one image, `web` and `worker` roles; compose with Postgres
- Documentation: README, AGENTS, CLAUDE, CONTRIBUTING, LICENSING,
  THIRD_PARTY_DATA, SECURITY, RECIPE_SPEC

[Unreleased]: https://github.com/yannicksuter/snap-cook/compare/v0.11.1...main
[0.11.1]: https://github.com/yannicksuter/snap-cook/compare/v0.11.0...v0.11.1
[0.11.0]: https://github.com/yannicksuter/snap-cook/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/yannicksuter/snap-cook/compare/v0.9.1...v0.10.0
[0.9.1]: https://github.com/yannicksuter/snap-cook/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/yannicksuter/snap-cook/compare/v0.8.1...v0.9.0
[0.8.1]: https://github.com/yannicksuter/snap-cook/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/yannicksuter/snap-cook/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/yannicksuter/snap-cook/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/yannicksuter/snap-cook/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/yannicksuter/snap-cook/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/yannicksuter/snap-cook/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/yannicksuter/snap-cook/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/yannicksuter/snap-cook/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/yannicksuter/snap-cook/releases/tag/v0.1.0
