"""Everything the agent says, in English and Hindi. Fixed text, so it is always polite and correct."""

TEXT = {
    "menu": ("Hello {name}, this is the repair service about your {appliance}, booked tomorrow {slot}. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.",
             "नमस्ते {name}, कल {slot} की रिपेयर विज़िट के बारे में कॉल है। पुष्टि के लिए 1, रद्द करने के लिए 2, समय बदलने के लिए 3 दबाएँ।"),
    "wrong_key": ("Sorry, that is not a valid choice.", "माफ़ कीजिए, यह विकल्प सही नहीं है।"),
    "confirm": ("Thank you, I will confirm it. A few quick questions first.", "धन्यवाद, मैं इसे पक्का करती हूँ। पहले कुछ छोटे सवाल।"),
    "cancel": ("Your visit is cancelled. There is no charge. Thank you for telling us.", "आपकी विज़िट रद्द कर दी गई है। कोई शुल्क नहीं है। धन्यवाद।"),
    "reschedule": ("Sure, let us find a better time. A few quick questions first.", "ज़रूर, दूसरा समय देखते हैं। पहले कुछ छोटे सवाल।"),
    "ask_problem": ("What is the problem with your {appliance}?", "आपके उपकरण में क्या समस्या है?"),
    "ask_landmark": ("Which landmark is near your home?", "आपके घर के पास कौन सा लैंडमार्क है?"),
    "ask_slot_confirm": ("Your visit is {slot}. Is that fine, or do you prefer another time?", "आपकी विज़िट {slot} है। क्या यह ठीक है, या कोई और समय चाहिए?"),
    "ask_slot_change": ("Which time suits you tomorrow? Open times are {open}.", "कल कौन सा समय ठीक रहेगा? खाली समय: {open}।"),
    "slot_vague": ("I need one exact time to send a technician. Please choose one: {open}.", "कृपया एक निश्चित समय चुनें: {open}।"),
    "slot_full": ("Sorry, {slot} is already full. Open times are {open}. Which one do you want?", "माफ़ कीजिए, {slot} भर चुका है। खाली समय: {open}। कौन सा चाहिए?"),
    "not_home": ("No problem, I will not confirm that time.", "कोई बात नहीं, मैं वह समय पक्का नहीं करूँगी।"),
    "sorry_repeat": ("Sorry, I did not get that.", "माफ़ कीजिए, मैं समझ नहीं पाई।"),
    "no_answer_known": ("I do not have that answer. I will ask a colleague to get back to you on it.", "इसका जवाब मेरे पास नहीं है। हमारे सहकर्मी आपको बताएँगे।"),
    "safety": ("Please stop using the appliance now and switch it off at the main switch if that is safe. If there is smoke or fire, leave and call 112. A person from our team will call you right away.",
               "कृपया उपकरण का उपयोग तुरंत बंद करें और सुरक्षित हो तो मेन स्विच बंद करें। धुआँ या आग हो तो बाहर जाएँ और 112 पर कॉल करें। हमारी टीम तुरंत आपसे संपर्क करेगी।"),
    "do_not_call": ("Understood. We will not call you again. Goodbye.", "ठीक है। हम आपको दोबारा कॉल नहीं करेंगे। नमस्ते।"),
    "done_confirmed": ("Your visit is confirmed for tomorrow {slot}. Goodbye.", "आपकी विज़िट कल {slot} के लिए पक्की है। नमस्ते।"),
    "done_new_date": ("I have released tomorrow's visit. A colleague will arrange a new date with you.", "कल की विज़िट हटा दी गई है। हमारे सहकर्मी आपसे नई तारीख तय करेंगे।"),
    "done_hold": ("A colleague will contact you to settle the visit. Goodbye.", "विज़िट तय करने के लिए हमारे सहकर्मी आपसे संपर्क करेंगे। नमस्ते।"),
}

SLOT_HINDI = {"09-11": "सुबह 9 से 11 बजे", "11-13": "सुबह 11 से दोपहर 1 बजे", "14-16": "दोपहर 2 से 4 बजे", "16-18": "शाम 4 से 6 बजे"}


def text(key: str, language: str, **values) -> str:
    return TEXT[key][1 if language == "hi" else 0].format(**values)
