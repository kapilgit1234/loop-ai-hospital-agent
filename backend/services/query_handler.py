import re

class QueryHandler:

    def parse(self, text):
        text = text.lower().strip()

        # -------------------------------
        # 1. Check for "tell me hospitals around <city>"
        # -------------------------------
        city_match = re.search(r"(?:around|in)\s+([a-z\s]+)", text)
        number_match = re.search(r"(\d+)", text)

        if "hospital" in text and city_match:
            city = city_match.group(1).strip()

            limit = 3   # default
            if number_match:
                limit = int(number_match.group(1))

            return {
                "action": "search_city",
                "city": city,
                "limit": limit
            }

        # -------------------------------
        # 2. Check for hospital confirmation:
        # “confirm if X in Y is in my network”
        # -------------------------------
        hosp_match = re.search(r"confirm if (.+?) in", text)
        city_match2 = re.search(r"in ([a-z\s]+)$", text)

        if hosp_match and city_match2:
            hospital = hosp_match.group(1).strip()
            city = city_match2.group(1).strip()

            return {
                "action": "check_hospital",
                "hospital": hospital,
                "city": city
            }

        # -------------------------------
        # 3. Out of scope
        # -------------------------------
        return {
            "action": "unknown",
            "message": "out_of_scope"
        }
