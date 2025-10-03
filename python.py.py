#!/usr/bin/env python
# coding: utf-8

# In[ ]:





# In[2]:


import pandas as pd
import requests
from bs4 import BeautifulSoup
import re
import os



# Load Input Excel file
input_df = pd.read_excel(r"C:\Users\Windows\Blackoffers\Input.xlsx")



def scrape_article(url):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        # Timeout set to 20 seconds
        response = requests.get(url, headers=headers, timeout=20)
        soup = BeautifulSoup(response.text, "html.parser")

        # Extract title
        title_tag = soup.find("h1")
        title = title_tag.get_text(strip=True) if title_tag else ""

        # Extract article text
        article_div = soup.find("div", class_="td-post-content")
        paragraphs = article_div.find_all("p") if article_div else []

        clean_text = []
        for p in paragraphs:
            for a in p.find_all("a"):  # remove links
                a.decompose()
            clean_text.append(p.get_text(strip=True))

        article_text = title + " " + " ".join(clean_text)

        # Clean text (keep stop words!)
        article_text = re.sub(r'http\S+|www\S+|https\S+', '', article_text)
        article_text = re.sub(r'\S+@\S+', '', article_text)
        article_text = re.sub(r'\+?\d[\d\s-]{8,}', '', article_text)
        article_text = re.sub(r'@[\w]+', '', article_text)
        article_text = re.sub(r'[^a-zA-Z0-9\s\.]', '', article_text)
        article_text = re.sub(r'\s+', ' ', article_text).strip()

        return article_text
    except Exception as e:
        print(f" Error scraping {url}: {e}")
        return ""


# Load custom stopwords folder
stopwords_folder = r"C:\Users\Windows\Blackoffers\StopWords"
custom_stopwords = set()
for filename in os.listdir(stopwords_folder):
    if filename.endswith(".txt"):
        filepath = os.path.join(stopwords_folder, filename)
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            stopword_list = f.read().splitlines()
            custom_stopwords.update(stopword_list)

custom_stopwords_list = list(custom_stopwords)
print(" Total stopwords loaded:", len(custom_stopwords))



#----------------------------------------------

def count_syllables(word):
    word = word.lower()
    syllables = re.findall(r'[aeiouy]+', word)
    return max(1, len(syllables))
    
def analyze_text(text, positive_words, negative_words):
    sentences = [s.strip() for s in re.split(r'[.!?]', text) if s.strip()]
    num_sentences = len(sentences)
    words = text.split()
    num_words = len(words)

    # Sentiment
    pos_score = sum(1 for w in words if w.lower() in positive_words)
    neg_score = sum(1 for w in words if w.lower() in negative_words)
    polarity = (pos_score - neg_score) / ((pos_score + neg_score) + 0.000001)
    subjectivity = (pos_score + neg_score) / (num_words + 0.000001)

    # Readability
    complex_words = [w for w in words if count_syllables(w) >= 3]
    num_complex_words = len(complex_words)
    avg_sentence_length = num_words / num_sentences if num_sentences > 0 else 0
    pct_complex_words = (num_complex_words / num_words) * 100 if num_words > 0 else 0
    fog_index = 0.4 * (avg_sentence_length + pct_complex_words)
    avg_words_per_sentence = avg_sentence_length
    avg_syllables_per_word = sum(count_syllables(w) for w in words) / num_words if num_words > 0 else 0
    avg_word_length = sum(len(w) for w in words) / num_words if num_words > 0 else 0
    personal_pronouns = len(re.findall(r'\b(I|we|my|ours|us|We|My|Ours|Us)\b', text))

    return {
        "POSITIVE SCORE": pos_score,
        "NEGATIVE SCORE": neg_score,
        "POLARITY SCORE": polarity,
        "SUBJECTIVITY SCORE": subjectivity,
        "AVG SENTENCE LENGTH": avg_sentence_length,
        "PERCENTAGE OF COMPLEX WORDS": pct_complex_words,
        "FOG INDEX": fog_index,
        "AVG NUMBER OF WORDS PER SENTENCE": avg_words_per_sentence,
        "COMPLEX WORD COUNT": num_complex_words,
        "WORD COUNT": num_words,
        "SYLLABLE PER WORD": avg_syllables_per_word,
        "PERSONAL PRONOUNS": personal_pronouns,
        "AVG WORD LENGTH": avg_word_length
    }

# ---------------------------
# Main Script
# ---------------------------

# Load positive/negative words dictionary (Master Dictionary)
with open("MasterDictionary/positive-words.txt", "r", encoding="utf-8", errors="ignore") as f:
    positive_words = set(f.read().splitlines())

with open("MasterDictionary/negative-words.txt", "r", encoding="utf-8", errors="ignore") as f:
    negative_words = set(f.read().splitlines())


# Prepare output DataFrame (same as Output Data Structure.xlsx)
output_df = input_df.copy()
for col in [
    "POSITIVE SCORE","NEGATIVE SCORE","POLARITY SCORE","SUBJECTIVITY SCORE",
    "AVG SENTENCE LENGTH","PERCENTAGE OF COMPLEX WORDS","FOG INDEX",
    "AVG NUMBER OF WORDS PER SENTENCE","COMPLEX WORD COUNT","WORD COUNT",
    "SYLLABLE PER WORD","PERSONAL PRONOUNS","AVG WORD LENGTH"
]:
    output_df[col] = None

for idx, row in input_df.iterrows():
    urlid = row["URL_ID"]
    url = row["URL"]
    print(f"Processing URL_ID {urlid}")

    # Scrape article
    text = scrape_article(url)
    if text:
        # Optional: Remove stop words
        tokens = text.lower().split()
        filtered_words = [w for w in tokens if w not in custom_stopwords_list]
        filtered_text = " ".join(filtered_words)  # Use this for analysis

        # Analyze
        metrics = analyze_text(filtered_text, positive_words, negative_words)

        # Fill DataFrame
        for col, val in metrics.items():
            output_df.at[idx, col] = val
    else:
        print(f"Skipped URL_ID {urlid}, no text extracted.")


# Save final output
output_df.to_excel("output_filled.xlsx", index=False)
print("Completed! Results saved to output_filled.xlsx")


