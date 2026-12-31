# FPL Reminder

[![Tests](https://github.com/KristofferM1996/fpl-reminder/actions/workflows/tests.yml/badge.svg)](https://github.com/KristofferM1996/fpl-reminder/actions/workflows/tests.yml)

**An email before every Fantasy Premier League deadline, and a small phone app with the same information. Both tell me who in my team is injured. Built in Power Automate and Power Apps.**

<img src="docs/app.png" alt="The app shows 25 hours and 35 minutes left, two players to check and the fixtures" width="300">

*The app in Power Apps. The deadline and fixtures are real, the two players are examples.*

The email flow runs in the cloud every morning at 8. If the deadline is less than 24 hours away, I get an email like this example:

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

`Power Automate` · `Power Apps` · `Power Fx` · `REST API` · `JSON` · `Outlook.com` · `Python` · `GitHub Actions`

## How it works

<img src="docs/flow.png" alt="A finished run in Power Automate, where every step has a green tick" width="640">

1. Get all gameweeks, clubs and players from FPL's public API.
2. Find the next deadline. Stop here if it is not soon.
3. Get my team and the fixtures, and keep the players who are injured, doubtful or suspended.
4. Write the email and send it.

The app uses a second flow with the same steps, but it answers the app instead of sending an email. The app asks for new data when it opens and when I tap **Refresh**. A timer keeps the countdown moving in between.

## Choices I can explain

- **No loops.** `Filter array` and `Select` go through all the players in one step each. A loop would use one action for every player.
- **If my team cannot be read, the email says so.** It must not say that everyone is fit just because the list is empty.
- **Norwegian time, also in summer.** FPL gives the time in UTC, and the flow converts it.
- **Nothing happens after the last gameweek**, when there is no next deadline.
- **The app does not talk to FPL itself.** The flow gets almost 2 MB from FPL and sends the app only what it shows.
- **The flows and the app are text files.** [`flow.json`](flow.json), [`app/flow.json`](app/flow.json) and [`app/screen.yaml`](app/screen.yaml) show every step and formula, so changes can be reviewed like other code.

## Testing a flow

A flow is hard to test in Power Automate, because you would have to wait for a real deadline. [`simulate.py`](simulate.py) runs the same flow files on a PC with made-up data and any date. It knows only what these flows use, and stops if it meets something else. The tests cover the cases above.

The simulator is my own copy of how Power Automate behaves, so it does not replace a real run. The picture above shows the first one. The app's screen has no automatic tests. I tried the published app with real data in a browser, not on a phone yet.

## Use it yourself

You need Python 3.12 or newer, and a Power Automate license that includes the HTTP action. That action is premium, so the app needs a Power Apps license too. I use the free trials.

```
python build.py --team 123456
```

The team number is in the address of your FPL points page. Then, in Power Automate:

1. Choose **My flows**, **Import**, **Import Package (Legacy)**, and upload `output/fpl-reminder.zip`.
2. Connect Outlook.com, and import.
3. Open the box **Settings** and write your own email address. Save, and turn the flow on.

For the app:

1. Import `output/fpl-app-data.zip` in the same way, and turn the flow on. It needs no connection.
2. Open the flow, delete its last step and add **Respond to a Power App or flow** with a text output called `data` and the value `@{string(outputs('App_data'))}`. Power Apps did not accept the imported step when I built this.
3. Make a blank phone app in Power Apps, and add the flow `FPLAppData` under **Power Automate**.
4. Copy everything in `app/screen.yaml`, select **Screen1** and press Ctrl+V. Set `OnVisible` on Screen1 to `Select(Refresh)`.

## Limits

- FPL shows others the team from the last gameweek. Transfers made after that are not included.
- FPL's API is public but has no documentation, so it can change without notice.
- The flows and the app stop when the trials end, unless there is a license.

The code was written with AI coding agents. Not connected to the Premier League.
