# Balitang Panalo posting plan (from Dec 23, 2026)

The owner's plan: five posts a day, each worth stopping for. The full plan is the "Balitang Panalo" part of the Dunong Promotion Masterplan. This file is what the scheduled tasks follow. If another file or an older note says something else about posts, reels or times, this file wins.

**Promise:** "Alamin kung may makukuha ka." Good news is the tone; useful news is the reason to follow.
**Main audience:** families watching for ayuda, benefits and payouts. Next: pensioners and students.

## The five posts

| Time | Post (`kind`) | What goes there |
|---|---|---|
| 10 AM | `Pwede mong i-claim ngayon` | 3 things people can still claim, join or use today, nearest deadline first (claim reel) |
| 12 nn | `Benefit` | the day's strongest benefit, ayuda or price relief |
| 3 PM | `Deadline` | the most useful date: a deadline, payout, holiday or schedule within the next 7 days |
| 6 PM | `Trabaho at estudyante` | a job, scholarship, training or free service |
| 8 PM | `Panalong Pinoy` | one Filipino win or kind act, to end on a happy note. **On Monday and Sunday the Top 10 reel takes this slot** |

- Never more than five a day (the Monday email doesn't count). Not every new story gets a post; all of them stay on the website.
- A slot may use any story of the last 7 days that is still true today and still claimable, not only this morning's. Don't give a story its own reel twice within 14 days. The claim reel may repeat an item until its deadline, but at least 1 of the 3 changes every day.
- If nothing good fits a slot, leave the slot empty. Don't fill it with weak news.
- **National first.** A story that helps only one town or province goes on the main page only when nothing national or region-wide fits. In the claim reel at most 1 of the 3 is local. News that aid was *already* given out is not a benefit post, because nobody can act on it.
- **Local stories** stay on the site's place pages and are shared by hand. Every day pick 1 local story for Facebook groups and put it in the 10 AM post's note: `Group share: <city> groups: <story link>`. Start with Metro Manila only, until the owner adds a city.
- TikTok and YouTube Shorts (uploaded by hand): only the 10 AM and 12 nn reels are a must. Begin those two notes with `TikTok at YouTube:`. The others are optional.
- Instagram is off: the account was banned for auto-posting. Never write Instagram captions or turn it on.

## Short reels

Made by `scripts/build_reels.py`; its top comment explains the `reel` field in stories.json. 12 to 20 seconds, one short line per screen, nothing cut off.

- `hook` (12 words at most) is the first thing on screen and answers "para sa akin ba ito?": "4Ps ang pamilya mo at may nag-aaral sa college?", "Wala pa rin ang 13th month pay mo?". Never open with the site's name, an agency's name, "Breaking" or "Good news!".
- `beats`: 2 to 4 pairs of question and answer (14 words at most). For benefits: Sino ang pwede? · Ano ang makukuha? · Kailan at saan? · Ano ang dadalhin? When the source doesn't say, leave that screen out or say where to ask. For wins: Ano ang nangyari? · Bakit panalo? with the best detail last, so the ending is worth waiting for.
- `claim` {what, who, until}: needed for the 10 AM reel. `until` is the deadline or the date it can be used.
- Only facts from the story's own source. Never guess.
- A reel that says "bukas" or "ngayon" must be true on the day it is posted. Rewrite and rebuild an old one first.
- Commands: `python3 scripts/build_reels.py story s1 s2` and `python3 scripts/build_reels.py claim s1 s2 s3` (writes reels/claim-<today>.mp4 and assets/claim-<today>.png). Look at one frame from every screen: is the text whole, readable and correct?

## Captions (Taglish; no "mga" before plural English words)

- **Facebook (`fbig`)**: line 1 repeats the hook or the benefit with the amount or date. Then 2 to 4 short lines with ✔ (sino, ano, kailan, saan). Then the story link. Then #BalitangPanalo and 1 or 2 tags that fit. The claim post gives each of the 3 its own link and ends with "May bagong tatlo bukas, 10 AM."
- Don't beg for shares or comments ("I-share kay Nanay", "Comment YES"). Facebook can demote that. Dates, amounts and steps get shared by themselves.
- **TikTok**: hook plus one line, "link sa bio", 4 or 5 hashtags. No links.
- **YouTube title**: how people search (benefit or agency, amount, date), under 90 characters, ends with #Shorts. **Description**: 2 lines, story link, Facebook https://www.facebook.com/profile.php?id=61596695147756, TikTok https://www.tiktok.com/@balitang.panalo, 2 or 3 tags, #Shorts.
- **Playlist**: "Paano I-claim: Benefits, Ayuda at Libreng Serbisyo", or "Top 10 Good News sa Pilipinas Ngayong Linggo" for the Top 10, or "Panalong Pinoy". Never use #PinoyPride.
- "Bahagi ng Dunong" is added automatically when a post goes out. Don't write it.

## kit.json

One object per post: `date`, `slot`: "day", `order` 1 to 5, `time` (exactly as in the table), `kind`, `title`, `file` (reels/…mp4), `image` (assets/…png), `fbig`, `tiktok`, `ytTitle`, `ytDesc`, `playlist`, `note`. Drop posts older than 7 days. Never change or remove a post whose time has passed: it is already on Facebook. One-space indent, non-ASCII unescaped. Then run `python3 scripts/check_kit.py`; it must say OK before you push.

## Top 10

Updated on the website every morning. Posted only twice a week: Monday ("Bagong Top 10") and Sunday ("Final Top 10"), as the 8 PM reel. The graphic is for Stories and the pinned post on those two days.

## What we measure every Sunday

Shares per post, average % watched, link clicks, returning visitors and channel members. First comparison: Jan 6, 2027. Posts before Dec 22, 2026 don't count, because the public could not see them.
