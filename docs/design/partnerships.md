# Partnership, independent characters and romance

## Confirmed invariants
- Exactly eight authored playable identities. Select one MC at start; MC persists for run.
- Seven others exist in the story and pursue independent arcs. They can be allies or enemies.
- Zero or one active partner. No reserve party roster. New partner requires a meaningful departure/recruitment interaction, not arbitrary inventory toggles.
- Solo travel is allowed but substantially harder; solo must not deadlock the campaign.
- Auto partner AI uses all its abilities; control can switch between MC/partner on short cooldown. Partner choice and active controlled character are separate state.
- All seven other characters are eligible for optional romance. Reunions with former partners can occur based on relationship history and circumstances.
- Leaving a partner can lead to friendship, estrangement, revenge, rivalry or hostility depending on previous affection and other context. Romance is not mandatory and hostility is not automatic.

## Proposed state model
Each character has independent arc stage, location, faction allegiance, objective, allegiance disposition and known evidence IDs. Each relationship pair tracks trust, affection, respect, values alignment, resentment, commitment state, promises, secrets disclosed or withheld, major shared events, separation reason and conditions for reconciliation. Numeric relationships may be internal; dialogue and journal surface readable cues, not hidden arbitrary traps. Record pair IDs canonically and direction-sensitive impressions where needed.

Partnership states: Unmet -> Encountered -> Candidate -> ActivePartner -> Separated -> (Candidate again | IndependentAlly | Rival | Hostile). Friendship and romance are independent labels/commitment transitions. Departures or enemy arcs can also arise from story decisions without replacement. Character state must not allow an ActivePartner and Hostile simultaneously; state transition is atomic. Never allow the MC as its own partner. When a partner leaves, return their attached equipment according to an explicit inventory rule (OPEN); do not silently delete items.

## Example consequence
A previous romantic partner learns the protagonist withheld a historical truth, then that they were replaced. Their response should be authored in terms of personality, trust, prior promises, affection, resentment, knowledge and faction values. They might leave heartbroken, ask for space, challenge the protagonist, reclaim a relic, join a rival organization, or remain willing to help. Former friends and rivals pursue their own objectives in the living world; hostility can culminate in a boss encounter built from their playable kit, with clear telegraphs and encounter-specific difficulty.

## Story and technical requirements
- Every character has a valid independent story path if never chosen.
- Dialogue conditions refer to stable facts, character ID, origin, prior event and commitment—not a long duplicate tree per pair.
- Mutually exclusive active partner changes are explicit and transaction-like; control resets to MC on departure. Recruitment/romance scene has clear player agency. A partner may decline or leave.
- One character being unavailable never locks required evidence; alternate quest route exists.
- Romance and platonic bonds offer equivalent combat potential. No relationship gated mandatory stats needed for story completion.
- Major sacrifices should be informed by earlier clues and voluntary decisions. Do not use romance as a punishment mechanic.
- Show warnings about foreseeable major relationship risks when narratively appropriate. Avoid guaranteeing exact outcomes in dialogue.

## Acceptance scenarios
1. Start any of eight identities: seven candidates, never self; at most one active partner.
2. Solo movement, combat, travel, story progression and saving are possible.
3. Switch control; reject within cooldown or when solo. AI does not continue issuing commands for the controlled character.
4. Replace active partner; persist their departure and independent objective; new partner becomes the only recruit.
5. Separated partner can remain ally, become hostile, or reconcile through author-authored conditions; reload does not undo decisions.
6. All 56 directed configurations valid from data; all 28 mechanical pairings have basic synergy or viable combat. Test player-facing dialogue/romance paths gradually.
