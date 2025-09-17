#!/usr/bin/env python3
"""
X.com (Twitter) Image Bot
Automatically posts images from upload_images folder with custom titles
"""

import os
import json
import time
import random
import shutil
import schedule
from datetime import datetime
from pathlib import Path
import tweepy
from dotenv import load_dotenv
from PIL import Image
import pytz

# Load environment variables
load_dotenv()

class TwitterImageBot:
    def __init__(self):
        """Initialize the Twitter bot with API credentials"""
        self.setup_api()
        self.load_config()
        self.upload_dir = Path("upload_images")
        self.posted_dir = Path("posted_images")
        self.ensure_directories()
        
    def setup_api(self):
        """Setup Twitter API client using credentials from environment"""
        try:
            # Get credentials from environment variables
            api_key = os.getenv('TWITTER_API_KEY')
            api_secret = os.getenv('TWITTER_API_SECRET')
            access_token = os.getenv('TWITTER_ACCESS_TOKEN')
            access_token_secret = os.getenv('TWITTER_ACCESS_TOKEN_SECRET')
            bearer_token = os.getenv('TWITTER_BEARER_TOKEN')
            
            if not all([api_key, api_secret, access_token, access_token_secret]):
                raise ValueError("Missing Twitter API credentials in environment variables")
            
            # Setup authentication
            auth = tweepy.OAuthHandler(api_key, api_secret)
            auth.set_access_token(access_token, access_token_secret)
            
            # Create API clients
            self.api_v1 = tweepy.API(auth)
            self.api_v2 = tweepy.Client(
                bearer_token=bearer_token,
                consumer_key=api_key,
                consumer_secret=api_secret,
                access_token=access_token,
                access_token_secret=access_token_secret
            )
            
            print("✅ Twitter API connected successfully!")
            
        except Exception as e:
            print(f"❌ Error setting up Twitter API: {e}")
            raise
    
    def load_config(self):
        """Load configuration from config.json"""
        try:
            with open('config.json', 'r') as f:
                self.config = json.load(f)
            print("✅ Configuration loaded successfully!")
        except FileNotFoundError:
            print("❌ config.json not found! Creating default config...")
            self.create_default_config()
        except Exception as e:
            print(f"❌ Error loading config: {e}")
            raise
    
    def create_default_config(self):
        """Create default configuration file"""
        default_config = {
            "custom_titles": [
                "Check out this amazing shot! 📸",
                "New post! What do you think? 🤔",
                "Sharing some visual inspiration ✨",
                "Here's something interesting 👀",
                "Fresh content coming your way! 🔥"
            ],
            "posting_schedule": {
                "enabled": True,
                "time": "09:00",
                "timezone": "UTC",
                "use_interval": False,
                "interval_minutes": 30
            },
            "settings": {
                "max_images_per_run": 25,
                "image_formats": [".jpg", ".jpeg", ".png", ".gif"],
                "shuffle_titles": True
            }
        }
        
        with open('config.json', 'w') as f:
            json.dump(default_config, f, indent=2)
        
        self.config = default_config
        print("✅ Default config.json created!")
    
    def ensure_directories(self):
        """Ensure required directories exist"""
        self.upload_dir.mkdir(exist_ok=True)
        self.posted_dir.mkdir(exist_ok=True)
        print(f"✅ Directories ready: {self.upload_dir} and {self.posted_dir}")
    
    def get_images_to_post(self):
        """Get list of images ready to post"""
        image_formats = tuple(self.config['settings']['image_formats'])
        images = []
        
        for file_path in self.upload_dir.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in image_formats:
                images.append(file_path)
        
        # Sort by creation time (oldest first)
        images.sort(key=lambda x: x.stat().st_ctime)
        
        max_images = self.config['settings']['max_images_per_run']
        return images[:max_images]
    
    def get_custom_title(self):
        """Get a custom title for the post"""
        titles = self.config['custom_titles']
        
        if self.config['settings']['shuffle_titles']:
            return random.choice(titles)
        else:
            # Use titles in order (cycle through them)
            if not hasattr(self, 'title_index'):
                self.title_index = 0
            
            title = titles[self.title_index % len(titles)]
            self.title_index += 1
            return title
    
    def validate_image(self, image_path):
        """Validate image file"""
        try:
            # Check file size (Twitter limit is 5MB for images)
            file_size = image_path.stat().st_size
            if file_size > 5 * 1024 * 1024:  # 5MB
                print(f"⚠️ Image {image_path.name} is too large ({file_size/1024/1024:.1f}MB)")
                return False
            
            # Try to open with PIL to validate
            with Image.open(image_path) as img:
                img.verify()
            
            return True
            
        except Exception as e:
            print(f"❌ Invalid image {image_path.name}: {e}")
            return False
    
    def post_image(self, image_path):
        """Post a single image to Twitter"""
        try:
            print(f"📤 Posting image: {image_path.name}")
            
            # Validate image first
            if not self.validate_image(image_path):
                return False
            
            # Get custom title
            title = self.get_custom_title()
            
            # Upload media using API v1
            media = self.api_v1.media_upload(str(image_path))
            
            if not media or not hasattr(media, 'media_id'):
                print("❌ Failed to upload media")
                return False
            
            # Post tweet using API v2
            response = self.api_v2.create_tweet(
                text=title,
                media_ids=[str(media.media_id)]
            )
            
            if hasattr(response, 'data') and response.data and 'id' in response.data:
                tweet_id = response.data['id']
                print(f"✅ Successfully posted! Tweet ID: {tweet_id}")
                print(f"📝 Title: {title}")
                return True
            else:
                print("❌ Failed to post tweet")
                return False
                
        except Exception as e:
            print(f"❌ Error posting image {image_path.name}: {e}")
            return False
    
    def move_posted_image(self, image_path):
        """Move posted image to posted_images folder"""
        try:
            # Create unique filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            new_name = f"{timestamp}_{image_path.name}"
            destination = self.posted_dir / new_name
            
            # Move the file
            shutil.move(str(image_path), str(destination))
            print(f"📁 Moved {image_path.name} to {destination.name}")
            return True
            
        except Exception as e:
            print(f"❌ Error moving image {image_path.name}: {e}")
            return False
    
    def run_posting_cycle(self):
        """Run one cycle of posting images"""
        print(f"\n🚀 Starting posting cycle at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Get images to post
        images_to_post = self.get_images_to_post()
        
        if not images_to_post:
            print("📭 No images found in upload_images folder")
            return
        
        print(f"📷 Found {len(images_to_post)} image(s) to post")
        
        # Post each image
        for image_path in images_to_post:
            print(f"\n📤 Processing: {image_path.name}")
            
            # Post the image
            if self.post_image(image_path):
                # Move to posted folder if successful
                self.move_posted_image(image_path)
                print(f"✅ Successfully processed {image_path.name}")
            else:
                print(f"❌ Failed to process {image_path.name}")
            
            # Add delay between posts to avoid rate limiting
            time.sleep(2)
        
        print(f"🏁 Posting cycle completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    def update_custom_titles(self, new_titles):
        """Update custom titles in config"""
        self.config['custom_titles'] = new_titles
        
        with open('config.json', 'w') as f:
            json.dump(self.config, f, indent=2)
        
        print("✅ Custom titles updated!")
    
    def start_scheduler(self):
        """Start the scheduled posting"""
        if not self.config['posting_schedule']['enabled']:
            print("⏰ Scheduled posting is disabled in config")
            return
        
        # Set timezone if configured
        timezone_str = self.config['posting_schedule'].get('timezone', 'UTC')
        try:
            timezone = pytz.timezone(timezone_str)
            print(f"🌍 Using timezone: {timezone_str}")
            
            # Set system timezone to match configured timezone (Unix systems)
            try:
                os.environ['TZ'] = timezone_str
                time.tzset()
                print(f"✅ System timezone set to {timezone_str}")
            except (OSError, AttributeError):
                print(f"⚠️ Could not set system timezone (Windows or restricted environment)")
                print(f"⚠️ Schedule will use local system time instead of {timezone_str}")
                
        except:
            print(f"⚠️ Invalid timezone {timezone_str}, using UTC")
            timezone = pytz.UTC
        
        schedule_time = self.config['posting_schedule']['time']
        use_interval = self.config['posting_schedule'].get('use_interval', False)
        interval_minutes = self.config['posting_schedule'].get('interval_minutes', 30)
        
        if use_interval:
            # Use interval-based posting
            schedule.every(interval_minutes).minutes.do(self.run_posting_cycle)
            print(f"⏰ Scheduler started! Posting every {interval_minutes} minutes")
        else:
            # Use daily posting at specific time
            schedule.every().day.at(schedule_time).do(self.run_posting_cycle)
            print(f"⏰ Scheduler started! Posting daily at {schedule_time} ({timezone_str})")
            
            # Show next run time for verification
            next_run = schedule.next_run()
            if next_run:
                print(f"📅 Next run scheduled for: {next_run}")
        
        print("🔄 Bot is running... Press Ctrl+C to stop")
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            print("\n👋 Bot stopped by user")

def main():
    """Main function"""
    print("🤖 Starting X.com (Twitter) Image Bot...")
    
    try:
        bot = TwitterImageBot()
        
        # Check if we should run once or start scheduler
        import sys
        if len(sys.argv) > 1 and sys.argv[1] == "post-now":
            print("🚀 Running immediate posting cycle...")
            bot.run_posting_cycle()
        else:
            print("⏰ Starting scheduled posting...")
            bot.start_scheduler()
            
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())