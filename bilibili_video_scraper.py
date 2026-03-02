#!/usr/bin/env python3
import requests
from bs4 import BeautifulSoup

def scrape_videos(url):
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')
    videos = soup.find_all('video')
    for video in videos:
        print(video['src'])

if __name__ == '__main__':
    url = input('Enter the Bilibili URL: ')
    scrape_videos(url)