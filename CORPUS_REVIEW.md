# Melora review sheet · 15 MVP approvals

On 2026-12-18 the project owner explicitly accepted SONG-001 through SONG-015 for the MVP subject to the six communication edits reflected below. All retain ai_assisted_draft origin. This decision establishes editorial acceptance only. No individual listening checks or comprehensive external verification were reported. **009, 010, 011, 013 and 014** still lack external language attribution. [songs.json](data/songs.json) is the working record.

## Future review checklist

1. Click the title for Apple Music metadata and listen to the intended version through an authorized service. Check language, spelling, year and credits. Artists are catalog credits, which may include composers. Year refers to the track listing, which may predate the film.
2. Open the corresponding song ID in the JSON. Compare the intended message with both possible listener readings. Would you share it in the proposed situation? Check the exclusion and the alternative interpretation. Subtle, moderate and high describe editorial impressions of emotional force.
3. Check each source against its supports list. Add language to that list only for an explicit external attribution. For a listening check alone, record the ID, language, reviewer and date under Human checks below. The validator will still show a missing external reference.
4. Set review_status to approved only after checking the facts and reading. Keep draft for revisions or mark rejected for an unsuitable record. Preserve the ID and AI origin after approval. Return revised readings to draft. Run the [offline checks](DEVELOPMENT_LOG.md#review-the-corpus) after each language group.

## Decision table

Track means catalog title, artists, project and year checked. Language means a separate published language reference. Review prompts include editorial questions even where the metadata is complete.

| ID and recording | Artists · language | Main reading · intensity | Intended message | Avoid for | Evidence | Check | Human status |
|---|---|---|---|---|---|---|---|
| SONG-001 [Delicate](https://music.apple.com/us/song/1440934254) | Taylor Swift · English | Tentative attraction · moderate | Signal openness | Direct first-move request | Track + language | Check privacy reading | MVP approved |
| SONG-002 [Enchanted](https://music.apple.com/us/song/1440935841) | Taylor Swift · English | Romantic fascination · high | Hope to meet again | Casual follow-up | Track + language | 2010 original, deluxe listing | MVP approved |
| SONG-006 [Someone Like You](https://music.apple.com/us/song/1544491998) | Adele · English | Grief with goodwill · high | Accept separation with affection | Engagement greeting | Track + language | Check album version | MVP approved |
| SONG-007 [Fix You](https://music.apple.com/us/song/1123076826) | Coldplay · English | Compassion and hope · high | Offer company | Unwanted intervention | Track + language | Check helper perspective | MVP approved |
| SONG-008 [Roar](https://music.apple.com/us/song/1440871461?l=en-US) | Katy Perry · English | Empowerment · high | Claim a voice | Conflict de-escalation | Track + language | Check boundary reading | MVP approved |
| SONG-003 [Iktara](https://music.apple.com/us/song/327458459) | Amit Trivedi, Kavita Seth, Amitabh Bhattacharya · Hindi | Affection or self-discovery · subtle | Hint at a new feeling | Firm declaration | Track + language | Check Ik Tara alias | MVP approved |
| SONG-004 [Agar Tum Saath Ho](https://music.apple.com/us/song/1071074558) | Alka Yagnik, Arijit Singh · Hindi | Painful longing · high | Acknowledge distance | Easy reconciliation | Track + language | Check two-voice reading | MVP approved |
| SONG-009 [Tere Bina](https://music.apple.com/us/song/264849919) | A.R. Rahman, Chinmayi Sripada, Murtuza Khan, Qadir Khan · Hindi | Devoted longing · high | Convey the value of someone’s presence | Casual flirting | Track only | Hindi version, 2006 soundtrack | MVP approved |
| SONG-010 [Channa Mereya](https://music.apple.com/us/song/1169015785) | Pritam, Arijit Singh · Hindi | Heartbreak and gratitude · high | Say goodbye kindly | Fresh start | Track only | Hindi, original mix | MVP approved |
| SONG-011 [Ilahi](https://music.apple.com/us/song/1070912815) | Pritam, Arijit Singh · Hindi | Restless curiosity · moderate | Celebrate independence | Promising stability | Track only | Hindi, exclude reprise | MVP approved |
| SONG-005 [Inkem Inkem Inkem Kaavaale](https://music.apple.com/us/song/1440643298) | Sid Sriram · Telugu | Delighted admiration · high | Express fulfillment | Subtle hint | Track + language | Check Kavale alias | MVP approved |
| SONG-012 [Samajavaragamana](https://music.apple.com/us/song/1493907867) | Sid Sriram · Telugu | Playful attraction · high | Flirt openly | Professional praise | Track + language | 2019 track, Sid version | MVP approved |
| SONG-013 [Maate Vinadhuga](https://music.apple.com/us/song/1441393541) | Sid Sriram · Telugu | Surprising attraction · moderate | Admit feelings beyond control | Firm commitment | Track only | Telugu, check title nuance | MVP approved |
| SONG-014 [Kadalalle](https://music.apple.com/us/song/1474048958) | Sid Sriram, Aishwarya Ravichandran · Telugu | Tender yearning · moderate | Share closeness across distance | Request for space | Track only | Telugu version, sea image | MVP approved |
| SONG-015 [Life of Ram](https://music.apple.com/us/song/1497600544) | Pradeep Kumar · Telugu | Contented solitude · subtle | Celebrate one’s own company | Urgent reconciliation | Track + language | Check alternate title | MVP approved |

## Attribution and imagery

- **003** · [MusicBrainz track 4](https://musicbrainz.org/release/73b7ae1d-f3c0-485d-a82a-041677c2dd9e) credits Kavita Seth and Amitabh Bhattacharya on vocals, Amit Trivedi as composer and Javed Akhtar as lyricist. Check this recording against alternate versions.
- **004** · The water reading was removed because a reliable basis was unavailable. Review whether the contrasting voices convey both hope and exhaustion.
- **005, 009, 014** · Daydreaming, an empty place and returning waves are editorial comparisons. Check whether the sea reading in 014 fits the Telugu usage. No artist intent is asserted.
- **006–015** · Read symbolic labels as proposed interpretations. Pay particular attention to 013’s internal dialogue and 015’s possible nostalgia. Separate what you can identify in the recording from what the analysis infers.

## Human checks

The blanket MVP decision is recorded above. No additional listening checks are recorded. Add one line per decision with song ID, date, reviewer, language check method, corrections and decision. Keep JSON status in sync. An approved-only file must pass approved mode before future ingestion.
