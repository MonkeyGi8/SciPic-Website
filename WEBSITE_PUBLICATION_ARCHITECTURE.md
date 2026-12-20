# SciPic website: curated publication boundary (V4)

## Production status (2026-12-20)
- Supabase production table `public.website_scipics` was created with RLS.
- 16 selected historical SciPics (two per category) copied from `articles`, `article_translations`, `article_sources` into `website_scipics`. All records are **draft**; no article has been publicly released.
- `anon`/`authenticated` are granted SELECT, subject to RLS `status='published' AND published_at <= now()`.
- Public roles have no INSERT, UPDATE or DELETE rights.
- `status='published'` requires full text, a publication time and an HTTPS image URL.
- Anonymous SELECT test returned 0 rows (expected, as all 16 are drafts).
- No source app tables, private storage bucket, iOS code or DNS entries changed.

## Content fields
`article_id` (unique, original reference), category ID, canonical category slug/name, title, short summary, long summary, why it matters, limits & uncertainties, confidence explanation/level, alt text, public image URL, structured source links, primary research link, surfaced/published dates, importance/confidence scores, featured rank, status, publication timestamp.

## Important: images are NOT contained in the SQL table
Original images live in private `scipic-images`. Keep it private.
Copy each selected original image, without cropping or recompression, to a **separate website-only public asset location** (e.g., `website-scipic-images` bucket or static GitHub site assets), and write the resulting HTTPS URL into `website_scipics.image_url`.
Do NOT embed the originals as giant database blobs, make the entire app image bucket public, or expose the service role key in browser code.
The 16 current rows have `image_url=NULL` and cannot be published until approved originals are copied.

## Publication approval
1. Verify the selected story's primary source, editorial copy, rights and original image.
2. Copy ONLY the corresponding image to the website asset location. Keep the exact bytes and aspect ratio; title/category belong outside the image.
3. Update the draft's `image_url` to that public asset URL.
4. Approve publication with `UPDATE public.website_scipics SET status='published', published_at=now() WHERE article_id='<approved UUID>'` from a privileged environment; the table's integrity constraint prevents incomplete publication.
5. Run `scripts/build_public_site.py` from a trusted environment with a **publishable/anon key only**, never service-role credentials. It requests **published** entries only and builds static site pages under `public_site/`.
6. Inspect the output and publish to `scipic.monkeyg.org` only with explicit user approval.

## Weekly automation (not activated)
Future Monday selection should:
- Select from curated, quality-reviewed source articles and ensure one new ID per ISO week.
- Rotate categories based on recent website publication history.
- Copy the exact original image to the website-only public storage location.
- Insert/update only the selected article in `website_scipics` as DRAFT, requiring a review/approval step before publishing.
- Once image and editorial QA pass, mark the row PUBLISHED and trigger the public-site builder.
The old workflow that queried the main article tables directly is intentionally disabled (`.github/workflows/scipic-weekly.yml.disabled`), so it cannot bypass the new publication boundary.

## Exact canonical category names
Space & Astronomy; Physics; Biology; Health & Medicine; Earth & Climate; Technology & AI; Archaeology & History; Chemistry & Materials.

## Build/test locally
```bash
python3 -m pip install requests beautifulsoup4
python3 scripts/build_public_site.py --check
# Once approved public rows exist:
export SUPABASE_URL='https://<project>.supabase.co'
export SUPABASE_PUBLISHABLE_KEY='<public project key>'
python3 scripts/build_public_site.py
```
The `public_site/` directory is deliberately excluded from version control until reviewed. The current staging website uses the historical selection and placeholder category visuals where exact private original images have not been imported. Do not publish it as final.
