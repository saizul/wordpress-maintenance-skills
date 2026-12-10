# Status update templates

Short, factual, with a time for the next update. No guesses about cause in early updates.
Bangla and English versions; adapt the channel (status page, Facebook page, WhatsApp group, email).

## Investigating

EN: We are aware that {{site}} is not loading for some visitors since {{time}}. We are
investigating and will post the next update by {{next_time}}. Orders already placed are safe.

BN: {{time}} থেকে কিছু ভিজিটর {{site}} খুলতে পারছেন না। আমরা বিষয়টি দেখছি, {{next_time}}-এর মধ্যে পরবর্তী আপডেট দেব। আগে করা অর্ডারগুলো নিরাপদ আছে।

## Identified

EN: We found the cause ({{short_cause}}) and are applying a fix. Next update by {{next_time}}.

BN: সমস্যার কারণ পাওয়া গেছে ({{short_cause}})। আমরা ঠিক করছি। {{next_time}}-এর মধ্যে আবার জানাব।

## Resolved

EN: {{site}} is working normally again since {{time}}. The outage lasted {{duration}}. If you
tried to order during this time and did not get a confirmation, please contact us at {{contact}}.

BN: {{time}} থেকে {{site}} আবার স্বাভাবিকভাবে চলছে। সমস্যাটি {{duration}} ছিল। এই সময়ে অর্ডার করে কনফার্মেশন না পেলে {{contact}}-এ যোগাযোগ করুন।

## Only claim what you know

- "Orders are safe" only if you checked the database is fine
- "No data was accessed" only after a security review, never in the first update
- Do not name a vendor or person as the cause in public updates

## Post-incident review (internal)

1. Timeline (detection, first response, mitigation, resolution) in local time
2. Impact: duration, pages affected, orders or leads lost if known
3. Root cause and contributing factors (why it was not caught earlier)
4. What went well, what was slow
5. Actions with an owner and a date (monitoring, alert routing, capacity, update process)
