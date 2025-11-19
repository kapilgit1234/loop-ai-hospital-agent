import pandas as pd

class HospitalSearchEngine:
    def __init__(self, csv_path):
        # Load CSV
        self.df = pd.read_csv(csv_path)

        # Normalize all text to lower case for easy searching
        self.df.columns = [c.strip().lower() for c in self.df.columns]
        for col in self.df.columns:
            if self.df[col].dtype == "object":
                self.df[col] = self.df[col].str.lower().fillna("")

    def search_by_city(self, city, limit=3):
        city = city.lower()
        # Filter rows where city column contains the city
        result = self.df[self.df['city'].str.contains(city)]
        return result.head(limit)

    def search_exact_hospital(self, hospital_name, city=None):
        hospital_name = hospital_name.lower()

        if city:
            city = city.lower()
            df_city = self.df[self.df['city'].str.contains(city)]
            df_hosp = df_city[df_city['hospital name'].str.contains(hospital_name)]
            return df_hosp
        
        # If city not specified
        return self.df[self.df['hospital name'].str.contains(hospital_name)]
