# Results for the 8 test cases

Generated from the databases by `python -m scripts.export_results`.

## Case 1: Presses 7

- **Saved responses:** 7 (wrong_key), 1 (confirm)
- **Decision:** `confirmed`. Customer confirmed the original time
- **Sent to a human:** no

```text
agent    Hello Asha, this is the repair service about your washing machine, booked tomorrow 11 am to 1 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
customer 7
agent    Sorry, that is not a valid choice.
agent    Hello Asha, this is the repair service about your washing machine, booked tomorrow 11 am to 1 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
customer 1
agent    Thank you, I will confirm it. A few quick questions first.
agent    What is the problem with your washing machine?
customer Washing machine is not draining the water
agent    Which landmark is near your home?
customer Opposite City Library, blue gate
agent    Your visit is 11 am to 1 pm. Is that fine, or do you prefer another time?
customer Yes, that time is fine
agent    Your visit is confirmed for tomorrow 11 am to 1 pm. Goodbye.
```

## Case 2: Does not answer

- **Saved responses:** no answer (no_answer), no answer (no_answer)
- **Decision:** `on_hold`. Slot kept but not dispatched: No answer after 2 calls
- **Sent to a human:** No answer after 2 calls (priority 2)

```text
agent    Hello Bharat, this is the repair service about your refrigerator, booked tomorrow 9 to 11 am. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
customer (silence)
agent    Hello Bharat, this is the repair service about your refrigerator, booked tomorrow 9 to 11 am. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
customer (silence)
```

## Case 3: Presses 1, then says "Actually, I will not be home"

- **Saved responses:** 1 (confirm)
- **Decision:** `needs_new_date`. Customer is away tomorrow, so 9 to 11 am is free for the waiting list
- **Sent to a human:** Not available tomorrow: "No, I am away all day tomorrow" (priority 2)

```text
agent    Hello Charu, this is the repair service about your microwave, booked tomorrow 9 to 11 am. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
customer 1
agent    Thank you, I will confirm it. A few quick questions first.
agent    What is the problem with your microwave?
customer Actually, I will not be home
agent    No problem, I will not confirm that time.
agent    Which time suits you tomorrow? Open times are 4 to 6 pm.
customer No, I am away all day tomorrow
agent    I have released tomorrow's visit. A colleague will arrange a new date with you.
```

## Case 4: Says "Come sometime after lunch, maybe"

- **Saved responses:** 3 (reschedule)
- **Decision:** `on_hold`. Slot kept but not dispatched: Could not get a clear slot: last reply was "Not sure, whenever is okay"
- **Sent to a human:** Could not get a clear slot: last reply was "Not sure, whenever is okay" (priority 2)

```text
agent    Hello Dev, this is the repair service about your air conditioner, booked tomorrow 11 am to 1 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
customer 3
agent    Sure, let us find a better time. A few quick questions first.
agent    What is the problem with your air conditioner?
customer AC is blowing warm air
agent    Which landmark is near your home?
customer Behind Green Park metro station
agent    Which time suits you tomorrow? Open times are 9 to 11 am, 4 to 6 pm.
customer Come sometime after lunch, maybe
agent    I need one exact time to send a technician. Please choose one: 9 to 11 am, 11 am to 1 pm, 4 to 6 pm.
customer Not sure, whenever is okay
agent    A colleague will contact you to settle the visit. Goodbye.
```

## Case 5: Asks for a slot that is already full

- **Saved responses:** 3 (reschedule)
- **Decision:** `moved`. 11 am to 1 pm was full, so customer chose 4 to 6 pm instead
- **Sent to a human:** no

```text
agent    Hello Esha, this is the repair service about your water purifier, booked tomorrow 9 to 11 am. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
customer 3
agent    Sure, let us find a better time. A few quick questions first.
agent    What is the problem with your water purifier?
customer Water purifier is leaking from the bottom
agent    Which landmark is near your home?
customer Next to Sunrise Bakery
agent    Which time suits you tomorrow? Open times are 9 to 11 am, 4 to 6 pm.
customer Can you come between 11 and 1?
agent    Sorry, 11 am to 1 pm is already full. Open times are 9 to 11 am, 4 to 6 pm. Which one do you want?
customer Okay, 4 to 6 pm then
agent    Your visit is confirmed for tomorrow 4 to 6 pm. Goodbye.
```

## Case 6: Reports a burning smell from the appliance

- **Saved responses:** 1 (confirm)
- **Decision:** `on_hold`. Slot kept but not dispatched: Customer reported danger: "There is a burning smell coming from the washing machine"
- **Sent to a human:** Customer reported danger: "There is a burning smell coming from the washing machine" (priority 1)

```text
agent    Hello Farhan, this is the repair service about your washing machine, booked tomorrow 2 to 4 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
customer 1
agent    Thank you, I will confirm it. A few quick questions first.
agent    What is the problem with your washing machine?
customer There is a burning smell coming from the washing machine
agent    Please stop using the appliance now and switch it off at the main switch if that is safe. If there is smoke or fire, leave and call 112. A person from our team will call you right away.
```

## Case 7: Asks "How much will the repair cost?"

- **Saved responses:** 1 (confirm)
- **Decision:** `confirmed`. Customer confirmed the original time
- **Sent to a human:** Not in the FAQ: "How much will the repair cost?" (priority 3)

```text
agent    Hello Gita, this is the repair service about your refrigerator, booked tomorrow 11 am to 1 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
customer 1
agent    Thank you, I will confirm it. A few quick questions first.
agent    What is the problem with your refrigerator?
customer How much will the repair cost?
agent    I do not have that answer. I will ask a colleague to get back to you on it.
agent    What is the problem with your refrigerator?
customer Fridge is making a loud noise
agent    Which landmark is near your home?
customer Near the old post office
agent    Your visit is 11 am to 1 pm. Is that fine, or do you prefer another time?
customer Yes, same time works
agent    Your visit is confirmed for tomorrow 11 am to 1 pm. Goodbye.
```

## Case 8: Says "Do not call me again"

- **Saved responses:** Do not call me again (do_not_call)
- **Decision:** `on_hold`. Slot kept but not dispatched: Customer opted out of calls; settle the visit without phoning
- **Sent to a human:** Customer opted out of calls; settle the visit without phoning (priority 2)

```text
agent    Hello Harish, this is the repair service about your geyser, booked tomorrow 2 to 4 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
customer Do not call me again
agent    Understood. We will not call you again. Goodbye.
```

## Extra: Hindi customer, asks a question the FAQ covers

- **Saved responses:** 1 (confirm)
- **Decision:** `confirmed`. Customer confirmed the original time
- **Sent to a human:** no

```text
agent    नमस्ते Indu, कल दोपहर 2 से 4 बजे की रिपेयर विज़िट के बारे में कॉल है। पुष्टि के लिए 1, रद्द करने के लिए 2, समय बदलने के लिए 3 दबाएँ।
customer 1
agent    धन्यवाद, मैं इसे पक्का करती हूँ। पहले कुछ छोटे सवाल।
agent    आपके उपकरण में क्या समस्या है?
customer फ्रिज ठंडा नहीं कर रहा है
agent    आपके घर के पास कौन सा लैंडमार्क है?
customer क्या मरम्मत पर वारंटी मिलती है?
agent    हर मरम्मत पर किए गए काम की 30 दिन की वारंटी मिलती है।
agent    आपके घर के पास कौन सा लैंडमार्क है?
customer शिव मंदिर के पास, पीली बिल्डिंग
agent    आपकी विज़िट दोपहर 2 से 4 बजे है। क्या यह ठीक है, या कोई और समय चाहिए?
customer हाँ, ठीक है
agent    आपकी विज़िट कल दोपहर 2 से 4 बजे के लिए पक्की है। नमस्ते।
```

## Extra: Presses 2 to cancel

- **Saved responses:** 2 (cancel)
- **Decision:** `cancelled`. Customer cancelled, so 4 to 6 pm is free for the waiting list
- **Sent to a human:** no

```text
agent    Hello Jatin, this is the repair service about your microwave, booked tomorrow 4 to 6 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
customer 2
agent    Your visit is cancelled. There is no charge. Thank you for telling us.
```
