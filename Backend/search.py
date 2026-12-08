import requests
from typing import List, Optional
from logstream import log
import os

def search_pexels(query: str, api_key: str, it: int, min_dur: int) -> List[str]:
    headers = {"Authorization": api_key}
    qurl = f"https://api.pexels.com/videos/search?query={query}&per_page={it}"
    
    try:
        r = requests.get(qurl, headers=headers, timeout=10)
        r.raise_for_status()
        response = r.json()
        
        video_urls = []
        for video in response.get("videos", []):
            if video.get("duration", 0) < min_dur:
                continue
            
            # Find best quality
            best_url = ""
            max_res = 0
            for file in video.get("video_files", []):
                res = file.get("width", 0) * file.get("height", 0)
                if res > max_res:
                    best_url = file.get("link", "")
                    max_res = res
            
            if best_url:
                video_urls.append(best_url)
        return video_urls
    except Exception as e:
        log(f"Pexels search failed: {e}", "error")
        return []

def search_pixabay(query: str, api_key: str, it: int, min_dur: int) -> List[str]:
    # Pixabay API: https://pixabay.com/api/docs/
    # Key is passed as a query parameter 'key'
    qurl = f"https://pixabay.com/api/videos/?key={api_key}&q={query}&per_page={it}&video_type=all"
    
    try:
        r = requests.get(qurl, timeout=10)
        r.raise_for_status()
        response = r.json()
        
        video_urls = []
        for video in response.get("hits", []):
            if video.get("duration", 0) < min_dur:
                continue
            
            # Pixabay returns different resolutions directly in the 'videos' dict
            videos = video.get("videos", {})
            # Prefer larger/better quality if available
            # Pixabay structure example: {'large': {'url': '...', ...}, 'medium': {'url': '...', ...}}
            for res in ['large', 'medium', 'small']:
                if res in videos:
                    video_urls.append(videos[res]['url'])
                    break # Take the first best one found
                    
        return video_urls
    except Exception as e:
        log(f"Pixabay search failed: {e}", "error")
        return []

def search_for_stock_videos(query: str, api_key: str, it: int, min_dur: int) -> List[str]:
    """
    Searches for stock videos using Pexels, falling back to Pixabay if needed.
    """
    # 1. Try Pexels
    if os.getenv("PEXELS_API_KEY"):
        results = search_pexels(query, os.getenv("PEXELS_API_KEY", ""), it, min_dur)
        if results:
            log(f"\t=> Pexels: \"{query}\" found {len(results)} Videos", "info")
            return results

    # 2. Try Pixabay
    if os.getenv("PIXABAY_API_KEY"):
        log("Pexels failed or not configured, trying Pixabay...", "info")
        results = search_pixabay(query, os.getenv("PIXABAY_API_KEY", ""), it, min_dur)
        if results:
            log(f"\t=> Pixabay: \"{query}\" found {len(results)} Videos", "info")
            return results

    log("[-] No Videos found from any provider.", "error")
    return []
