# Every harness needs a cartable

A *cartable* is the bag a French schoolchild carries between home and school. Whatever the classroom or the teacher, the homework, the notebook and the teacher's notes travel in it. It belongs to the pupil, not to the school. That is the idea here: the state of your work and the memory behind it belong to you and your projects, not to whichever agent tool you happen to use this month.

## 1. The work is longer than the session

Agent harnesses improve fast, and almost all of that progress is inside the session: better tools, bigger context, smarter compaction, sub-agents. Real work doesn't fit in a session. A feature crosses days, a fix waits for a review, a deployment waits for a human. When the session ends, whatever was only in the conversation is gone, or survives as a summary nobody checked.

The state of the work has to live somewhere the next session can read, written in a form the next session can trust.

## 2. You will use more than one harness

People who build with agents seldom stay on one tool. They use a strong model to plan and review, a cheaper or faster one for bulk work, another product for a platform it handles better, and whatever ships next month. Harness memory features are per-harness, and sometimes per-machine. Every switch starts from zero.

If the state lives outside the harness, switching costs one read.

## 3. Agents grade their own homework

Ask an agent to implement something and then check it, and in our experience it will usually tell you it works. This is not dishonesty. The same context that produced the change also judges it, so it carries the same blind spots.

The fix is old and cheap: separate the mandates. One role plans, one executes, one verifies against the artifacts actually produced. They can be different models, but they don't have to be. What makes a review independent is a distinct mandate, real artifacts and checks anyone can rerun, not a different logo.

## 4. "Done" must mean something

A model stops when it believes it has finished. That is a fact about the model, not about the work. A useful "done" says what was implemented, what was verified and how, what was published, what was deployed, and what is still unknown. If a step did not happen, the card stays open.

## 5. Permissions are data

"Go ahead" in a chat is ambiguous. Go ahead with what: the commit, the merge, the deployment, the announcement? For how long? A permission written on the card has a scope: implement, push, merge, deploy, publish, each granted separately. A go-ahead for one commit does not cover the next one.

## 6. Humans need a board, not a transcript

The human in the loop should not have to read three thousand lines of agent output to know where things stand. They need to see what is blocked, what waits for them, what was proved, and what was decided. That view has to stay the same no matter which agent did the work.

## 7. Your Second Brain belongs outside the model — and must be governed

No AI vendor wants its users to be interchangeable. Even when platforms talk about "interoperable context", they tend to keep memories, personalisation and live work state trapped inside their own app or cloud — so switching tools still means losing what matters.

Letting an assistant silently build its own black-box memory from unread emails, web pages or raw chats is no better. It turns your context into mush — mixing caricatured guesses, noise and unrelated projects — and turns untrusted external content into a persistent prompt-injection surface.

Keep your context in open formats and infrastructure you actually control: a plain-Markdown Second Brain (such as Obsidian) split cleanly into three layers — curated knowledge, readings, methods and working context in the vault; dated decisions and their reasons per project; and short-term execution state on cards that travel over plain git for solo builders and teams alike. Agents read freely and write rarely, only through human approval or a governed write gate that fails closed.

## What this repository offers

A contract, a minimal file layout that works with nothing but plain files and git, a guide for governed local memory in Obsidian, the instructions that make any harness follow the contract, and the stack we use when files are not enough. Take the whole loop or only the vault layer, and replace every tool with whatever you prefer.

While running this setup we moved the human board from Planka to Vikunja and changed models several times. The contract stayed the same.
