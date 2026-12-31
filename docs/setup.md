# Set up FPL Reminder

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
