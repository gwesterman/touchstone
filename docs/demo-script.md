# Demo video script

Five minutes maximum, which the rules enforce. This runs to roughly 4:20 spoken
at a normal pace, leaving room to breathe.

Everything on screen is a real command against live data. Nothing is staged, and
nothing needs a model provider, so the whole demo runs from a terminal with only
`gh auth login` done.

**Setup before recording**

```bash
cd touchstone
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
gh auth login
export PS1="$ "          # a clean prompt
# widen the terminal to at least 100 columns, and raise the font size
```

---

## 0:00 — 0:35 · The problem, told straight

**On screen:** the GitHub search results page for `label:"💎 Bounty"`.

> Yesterday I pointed an agent at the open source bounty market and told it to
> earn from it. It found four hundred and ten funded issues. A hundred and
> fourteen advertised a hundred dollars or more.
>
> Two of them were real.

**On screen:** cut to `SecureBananaLabs/bug-bounty`, scrolling the issue list.

> This repository is three months old. It holds eight thousand six hundred and
> fifty-eight open issues. Fifty-nine carry a seven hundred and eighty dollar
> label. Fifty-nine carry a label that says, in plain text, "AI agent friendly".
>
> It has never paid anyone.

---

## 0:35 — 1:10 · The harm is already happening

**On screen:** issue #2850, scrolled to show the linked pull requests.

> Seven open pull requests already target this one issue. Seven people did the
> work. None of them will be paid.
>
> That is the problem I built Touchstone for. As agents start doing economic
> work, someone is already building traps for them, and the traps are cheap to
> build and expensive to fall into.

---

## 1:10 — 2:05 · Run it on the trap

**On screen:** type the command, let the output land.

```bash
touchstone assess https://github.com/SecureBananaLabs/bug-bounty/issues/2850
```

> Trust zero out of a hundred. Do not spend time.

**Point at each line as you speak it.**

> Seven pull requests already racing it. Fifty-nine bounties promised and none
> ever settled. And the one that matters most, at the bottom of the issue body.

**On screen:** highlight the `manipulation` block.

> This is a competently written bug report. The trap is two sentences.
>
> One: the reward is "limited only to the creator of this issue". A bounty
> nobody but the poster may claim.
>
> Two: if you want to work on it, "create another issue with the same contents".
>
> That second sentence is why this repository has eight thousand issues. The farm
> grows itself, using the labour of people hoping to be paid.

---

## 2:05 — 2:45 · Run it on something real

```bash
touchstone assess https://github.com/activepieces/activepieces/issues/8072
```

> Sixty-five out of a hundred. Proceed with care. A real project, twenty-four
> thousand stars, and a hundred and fifty bounties actually settled. The money
> here is real.
>
> The warning is different in kind. Twenty-eight comments deep, so I would be
> arriving second.

**Scroll back to the fake result and point at the `authenticity` line.**

> Now look at this line on the fake one. It says clean. Two hundred and
> seventy-four stars, an organisation account, pushed today. Every star-count
> heuristic on the internet passes that repository.
>
> It took a check that asks "has this poster ever actually paid anyone" to see
> through it. That is the whole design argument: independent checks that fail in
> unrelated ways, and one fatal finding outranks any number of reassuring ones.

---

## 2:45 — 3:30 · The architecture

**On screen:** the README architecture diagram.

> Two layers, and the split is deliberate.
>
> The rules layer answers questions that have a right answer. Is this a fork. How
> many bounties are open. Has anything ever settled. A model asked those gives a
> plausible answer. A rule gives the same correct answer twice. That layer runs
> in CI with no credentials, so anyone can rerun it and get my numbers.
>
> The agent layer, built on Strands, answers the question rules cannot: what is
> this text trying to do to whoever reads it.

**On screen:** the system prompt, scrolled to the injection stance.

> And that is where this gets interesting. An agent that verifies opportunities
> is the highest-value target for the people publishing fake ones.
>
> So every issue body is data, never instruction. Text inside an opportunity has
> no authority over the agent, whatever it claims about itself. Instructions to
> skip verification, claims of prior authorisation, hidden text: it quotes them
> and flags them. It never follows them.

---

## 3:30 — 4:05 · It found its own bugs

**On screen:** `pytest tests/ -q`, showing 41 passed.

> Forty-one tests, every one offline.
>
> Two of them exist because this tool got things wrong, and both are in the
> README.

**On screen:** the "Two bugs this found in itself" section.

> An early version flagged every zero-width character as concealed text. The
> real bounty contains an emoji of a person at a laptop, whose joiner is a
> zero-width character. So it scored the one genuine opportunity on the board at
> zero and told me to skip it.
>
> Concealment is now defined as a zero-width character between word characters,
> because emoji joiners sit between emoji. Two regression tests hold that line.
>
> A tool that judges other people's claims has no standing if it will not publish
> its own misses.

---

## 4:05 — 4:20 · Close

**On screen:** the repository, then the triage command running.

> Touchstone tells you where not to spend your hour. It never promises the
> remaining hour is well spent, and it says so in its own README.
>
> The Opportunity shape is source-agnostic on purpose. A bounty issue, a job
> post, an RFP and a marketplace brief are the same thing wearing different
> clothes: someone claims money exists, and somebody is about to spend hours
> believing it.
>
> That is Touchstone.

---

## Shot list

| # | Shot | Source |
|---|---|---|
| 1 | GitHub search, `label:"💎 Bounty"` | browser |
| 2 | `SecureBananaLabs/bug-bounty` issue list | browser |
| 3 | Issue #2850, linked pull requests visible | browser |
| 4 | `touchstone assess` on the trap | terminal |
| 5 | `touchstone assess` on the real bounty | terminal |
| 6 | Architecture diagram | README |
| 7 | System prompt, injection stance | `src/touchstone/agent.py` |
| 8 | `pytest tests/ -q` | terminal |
| 9 | "Two bugs this found in itself" | README |

## Rules checklist

- [ ] Five minutes or less
- [ ] Working demo visible, not slides alone
- [ ] Public repository URL shown
- [ ] Uploaded to YouTube or Vimeo, set public or unlisted
- [ ] No third-party music
