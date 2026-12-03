# Inbox: drop files here for Claude

Anything in this folder is private to the repository. It is **not** shown on brianyue.me until Claude sorts it.
**Upload here, not to the top folder of the repository.** Files in the top folder used to be published as-is; they are now blocked, but the inbox is the right place.

Drop files in, then tell Claude "I uploaded files to the inbox". Claude renames, crops and converts them, puts each one where it belongs, and clears the inbox.

## How to upload

1. Go to https://github.com/byue2006/eportfolio/upload/main/inbox
2. Drag in your files (photos, logos, PDFs: any format, up to 25 MB each, up to 100 at once).
3. Click the green **Commit changes** button at the bottom.
4. Tell Claude in chat.

File names don't matter, but a hint helps, e.g. `portrait.jpg`, `playseat-car.jpg`, `aiaa-talk.jpg`.

## 3D models (CAD)

Done so far: the shear-force balance (the hero of its page), the forward closure, the standard train head, and the Vanguard shuttle (About page). To add another, upload to the inbox. Claude converts them into a model visitors can rotate and zoom on the project page.

**Onshape** (shear-force balance, forward closure):

1. Open the document. At the bottom, right-click the tab you want: the **Assembly** tab for the whole balance, or the **Part Studio** tab for the closure.
2. Click **Export…**
3. **Format: STEP**. Leave the other options as they are. Choose **Download**, then **Export**.

**SolidWorks:** File → Save As → "Save as type: **STEP AP214 (*.step)**" → Save.

Name the files `closure.step`, `shear-balance.step`, `carriage.step` (or tell Claude which is which). Over 25 MB? Right-click → Compress to ZIP, and upload the zip.

Only include parts you designed, plus the off-the-shelf parts they bolt to (rail, carriage, load cell). Leave out the NC State tunnel hardware, and check with the lab and Duke Aero that they're fine with the model being public.

## Videos

Under 25 MB: upload to the inbox. Any phone video is fine. Claude shrinks it, strips location data, and fixes iPhone HDR colors.

Over 25 MB, pick one:

- **Windows:** open the video in **Clipchamp** (built in), trim it, then Export → **720p** or **1080p**, and upload that.
- **Or** put it on YouTube as **Unlisted** and paste the link in chat. The site plays YouTube videos the same way.

Say what each clip is: a silent loop (like the hot fire) or a video with sound (like the toy video).

## "File too large" when uploading?

GitHub's upload page takes files up to **25 MB each**. Full-resolution edits from Lightroom are often bigger. The site never shows a photo larger than 2000 px, so export smaller copies.

**Lightroom Classic:**

1. In the Library grid, select the photos (Ctrl+click, or Ctrl+A for all).
2. Press **Ctrl+Shift+E** (File → Export).
3. **Export Location:** pick a folder, e.g. Desktop → "Portfolio export".
4. **File Settings:** Image Format **JPEG**, Quality **80**, Color Space **sRGB**.
5. **Image Sizing:** tick **Resize to Fit**, choose **Long Edge**, type **3000** pixels.
6. **Metadata:** choose **Copyright Only**. This also removes GPS location.
7. Click **Add** (bottom-left) and name the preset "Portfolio web", so next time it's one click.
8. Click **Export**.

Each photo comes out around 1–3 MB, well under the limit. Upload those exported copies, not the originals.

**Phone or other apps:** export or share as JPG at "Large" or about 3000 px instead of "Actual size".

## What's missing on the site

**Empty boxes on the site right now. These matter most:**

- [x] **Portrait.** Done: the suit photo at Duke, on the home and About pages.
- [x] **PlaySeat.** Done: final chair, rear view, cane attachment, and the test results from the poster.
- [x] **PlaySeat:** done. The chair beside car 63, plus sketches, the Pugh matrix and both prototypes from the oral presentation.

**Nice to have.** Each one adds a photo to a page that doesn't have one there yet:

- [x] **Forward closure:** done, the April 2026 static hot fire.
- [x] **TTBW paper:** done, three photos from AIAA AVIATION 2026. (A photo of you *at the podium* would still be great.)
- [x] **Happy Meal train:** the Toy Fair poster is up (credited to Saina and Mariangle). Still welcome: the booth, a costume photo, or the toy video.
- [x] **ISSDC:** done. The national team with the trophy, the rocket garden, and you with your dad.
- [x] **Happy Meal train:** EGR Corp logo, done.
- [ ] **Teaching:** you leading a lab or office hours.
- [x] **Coaching:** done, three photos of you coaching on the coaching page.
- [ ] **Shear-force balance:** any photo of the real parts or hardware, if it was built.

**Unused images, kept for now (Nov 2026).** Nothing on the site shows these; say the word and they go: `images/ttbw-diagram.webp` (the old TTBW diagram, replaced by the redrawn figure) and `images/balance-rear.webp` (a rear render of the shear balance).

Please don't upload photos where the PlaySeat client's face is visible, unless his family has said it's fine to put online.

**Words, not files.** Just answer these in the chat:

- [x] Happy Meal train: done. Engineer alongside the team, most of the CAD.
- [x] Teaching and coaching reflections: done (leadership; breaking concepts down to fundamentals).
- [x] TTBW sources: 53. The chart is redrawn from the paper's reference list as Fig. 7 on the TTBW page.
- [x] ISSDC robots: your design, 3D models by Kelly Wang. Done.
- [x] Forward closure: the April 2026 static hot fire used your closure. Done.
- [x] Shear-force balance: male-female interface from a grad student, who flagged the friction and suggested carriages. Done.
- [x] PlaySeat: rear casters offset the CG shift (front and rear casters); material is polycarbonate (per the poster). Done.
- [x] Coaching: both placements were girls' basketball (from your high-school résumé). Done.
- [ ] Coaching Fig. 4 (volleyball, dark gym): are you the one in sunglasses?
- [ ] ISSDC China Finals photo: are you crouching in front, and which year was it?

**Files to send when ready:**

- [ ] **GE bracket photos** (any names; drop them in the top folder): a render or section view of the final design, V2 vs V6 section views, the four stress plots on the final version, one singularity refinement pair. (The Ashby chart is already in, from your report.) Optional: a STEP export of the final bracket for a 3D viewer.

- [ ] **Updated résumé PDF.** It should say "sole author" for the TTBW paper and list Duke Aero from August 2024. Upload it and it replaces `resume.pdf`. Before exporting from Word, set File → Properties → Title to "Brian Yue Résumé": right now the browser tab shows "Resume ME".

- [ ] **Google Search Console** (so the site shows up on Google and in Gemini): go to search.google.com/search-console, add the property as a **URL prefix**, `https://brianyue.me/`, pick **HTML tag**, and send Claude the line it shows you. Then click Verify once Claude says it's live.
- [ ] **Link the site from LinkedIn** (Contact info → Website, and the Featured section) and your GitHub profile.

**Cloudflare:** nothing to do. `www.brianyue.me` is set up from the project files now.

## Already done (no need to send)

Logos for NC State, Duke and Tsinghua International School; résumé; drawings; project figures.

## Volleyball, basketball, music, photography

Personal photos can skip the inbox. Upload them straight into their folder and they appear in that section of brianyue.me/personal by themselves, about 2 minutes later:

- Volleyball: https://github.com/byue2006/eportfolio/upload/main/personal/volleyball
- Basketball: https://github.com/byue2006/eportfolio/upload/main/personal/basketball
- Music: https://github.com/byue2006/eportfolio/upload/main/personal/music
- Photography: https://github.com/byue2006/eportfolio/upload/main/personal/photography

If you're not sure where something goes, put it in the inbox.
