# Interview notes (Ritik ke liye)

## 60 second pitch (English mein bolna)

"I benchmarked India's five listed fast-food operators: Domino's, two KFC franchisees, McDonald's West and Burger King. All of them grow sales 13 to 28 percent a year, but only Domino's makes a healthy profit. The reason is the store model: after Ind AS 116, rent shows up as depreciation and interest, and those take 14 to 20 percent of sales. So I would track store-level return on capital, not just sales growth. I built it in Excel with a Bear/Base/Bull scenario, checked the numbers in SQL and Python, and modelled it for Power BI."

## Interviewer kya poochega, tum kya bologe

| Sawaal | Jawab (simple) |
| --- | --- |
| Data kahan se liya? | Public consolidated financials, screener.in se, FY22 se FY26 aur Sep 2026 tak TTM |
| EBITDA kaise nikala? | Operating profit = Sales minus operating expenses. Ind AS 116 ke baad rent isme nahi hota |
| Ind AS 116 kya hai? | Lease accounting rule. Rent expense ki jagah right-of-use asset ka depreciation aur lease liability ka interest aata hai |
| Devyani ki growth itni zyada kyun? | Stores badhe, aur Thailand ka KFC business acquire hua. Isliye organic growth headline se kam hai |
| Sabse healthy kaun? | Jubilant: 20% EBITDA margin, 2.4x interest cover, net profit positive |
| Burger King mein kya accha hua? | EBITDA margin 6.5% se 11.6% hua, lekin depreciation + interest abhi bhi 20.5% of sales hai, isliye loss |
| Scenario kaise kaam karta hai? | FY27 Scenario sheet mein D3 = 1, 2 ya 3. Growth aur margin upar-neeche hote hain, PBT apne aap badalta hai |
| Data check kaise kiya? | Sales minus expenses = operating profit har company ke liye, difference sirf Rs 1 crore rounding |
| Agar time hota to aur kya karte? | Store count aur same-store sales growth daal ke revenue per store aur payback period nikalta |

## Khud practice karo (3 baar)

1. Excel kholo, `FY27 Scenario` sheet mein D3 ko 1, 2, 3 karke dekho, PBT kaise badalta hai.
2. `Ratios` sheet mein kisi bhi cell pe click karke formula padho, aur samjho kahan se aa raha hai.
3. Upar wala 60 second pitch phone pe record karo, sunke dobara bolo.
