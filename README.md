# FPL Reminder

[![Tests](https://github.com/KristofferM1996/fpl-reminder/actions/workflows/tests.yml/badge.svg)](https://github.com/KristofferM1996/fpl-reminder/actions/workflows/tests.yml)

**A Power Automate flow that emails me before every Fantasy Premier League deadline, and tells me who in my team is injured.**

The flow runs in the cloud every morning at 8. If the deadline is less than 24 hours away, I get an email like this example:

> **Gameweek 19**
>
> Deadline: **Friday 1 January 19:30**
>
> **Check these players**
> - **Virgil**: Knee injury - 50% chance of playing
>
> **Fixtures**
>
> Fri 21:00 Leeds – Everton<br>
> Sat 13:30 Brighton – Man Utd<br>
> *and the eight other matches*

`Power Automate` · `REST API` · `JSON` · `Outlook.com` · `Python` · `GitHub Actions`

## How it works

<img src="docs/flow.png" alt="A finished run in Power Automate, where every step has a green tick" width="640">

1. Get all gameweeks, clubs and players from FPL's public API.
2. Find the next deadline. Stop here if it is not soon.
3. Get my team and the fixtures, and keep the players who are injured, doubtful or suspended.
4. Write the email and send it.

## Choices I can explain

- **No loops.** `Filter array` and `Select` go through all the players in one step each. A loop would use one action for every player.
- **If my team cannot be read, the email says so.** It must not say that everyone is fit just because the list is empty.
- **Norwegian time, also in summer.** FPL gives the time in UTC, and the flow converts it.
- **Nothing happens after the last gameweek**, when there is no next deadline.
- **The flow is a text file.** [`flow.json`](flow.json) shows every step, so changes can be reviewed and tested like other code.

## Testing a flow

A flow is hard to test in Power Automate, because you would have to wait for a real deadline. [`simulate.py`](simulate.py) runs the same `flow.json` on a PC with made-up data and any date. It knows only what this flow uses, and stops if it meets something else. The tests cover the cases above.

The simulator is my own copy of how Power Automate behaves, so it does not replace a real run. The picture shows the first one.

## Use it yourself

You need Python 3.12 or newer, and a Power Automate license that includes the HTTP action. That action is premium. I use the free trial.

```
python build.py --team 123456
```

The team number is in the address of your FPL points page. Then, in Power Automate:

1. Choose **My flows**, **Import**, **Import Package (Legacy)**, and upload `output/fpl-reminder.zip`.
2. Connect Outlook.com, and import.
3. Open the box **Settings** and write your own email address. Save, and turn the flow on.

## Limits

- FPL shows others the team from the last gameweek. Transfers made after that are not in the email.
- FPL's API is public but has no documentation, so it can change without notice.
- The flow stops when the trial ends, unless there is a license.

The code was written with AI coding agents. Not connected to the Premier League.
