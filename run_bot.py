#!/usr/bin/env python3
"""
Simple runner script for the Twitter bot
"""

import sys
import os
from twitter_bot import TwitterImageBot

def main():
    print("🤖 X.com (Twitter) Image Bot Runner")
    print("=" * 40)
    
    # Check if .env file exists
    if not os.path.exists('.env'):
        print("❌ No .env file found!")
        print("📝 Please copy .env.example to .env and add your Twitter API credentials")
        print("\nTo create .env file:")
        print("cp .env.example .env")
        print("# Then edit .env with your actual Twitter API credentials")
        return 1
    
    try:
        bot = TwitterImageBot()
        
        if len(sys.argv) > 1:
            command = sys.argv[1].lower()
            
            if command == "post-now":
                print("🚀 Running immediate posting cycle...")
                bot.run_posting_cycle()
                
            elif command == "update-titles":
                print("📝 Update custom titles:")
                print("Enter new titles (one per line, empty line to finish):")
                new_titles = []
                while True:
                    title = input("Title: ").strip()
                    if not title:
                        break
                    new_titles.append(title)
                
                if new_titles:
                    bot.update_custom_titles(new_titles)
                else:
                    print("No titles entered.")
                    
            elif command == "schedule":
                print("⏰ Starting scheduled posting...")
                bot.start_scheduler()
                
            elif command == "test":
                print("🧪 Testing bot setup...")
                images = bot.get_images_to_post()
                print(f"📷 Found {len(images)} images ready to post")
                if images:
                    print("Images found:")
                    for img in images:
                        print(f"  - {img.name}")
                else:
                    print("💡 Add some images to the 'upload_images' folder to get started!")
                    
            else:
                print(f"❌ Unknown command: {command}")
                print_usage()
                return 1
        else:
            print_usage()
            
    except KeyboardInterrupt:
        print("\n👋 Bot stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1
    
    return 0

def print_usage():
    print("\nUsage:")
    print("  python run_bot.py [command]")
    print("\nCommands:")
    print("  post-now      - Post images immediately (one cycle)")
    print("  schedule      - Start scheduled posting")
    print("  update-titles - Update custom post titles")
    print("  test          - Test bot setup and show available images")
    print("\nExamples:")
    print("  python run_bot.py test           # Check setup")
    print("  python run_bot.py post-now       # Post immediately")
    print("  python run_bot.py schedule       # Start scheduler")

if __name__ == "__main__":
    exit(main())