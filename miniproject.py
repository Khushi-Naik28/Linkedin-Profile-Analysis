import requests
import json
import os
import pandas as pd
import streamlit as st
from streamlit_option_menu import option_menu
from dotenv import load_dotenv
import re
import google.generativeai as genai

# Load environment variables
load_dotenv()

# Configure Gemini AI
genai.configure(api_key=os.getenv('GOOGLE_API_KEY'))
model = genai.GenerativeModel("gemini-1.5-flash")

# Page configuration
st.set_page_config(
    page_title="LinkedIn profile analysis",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Function to scrape posts from LinkedIn
def scrapeposts(purl):
    """
    Scrape and analyze LinkedIn posts for the given profile URL
    """
    api_url = "https://fresh-linkedin-profile-data.p.rapidapi.com/get-profile-posts"
    querystring = {"linkedin_url": purl, "type": "posts"}
    headers = {
        "X-RapidAPI-Key": os.getenv("RAPID_API_KEY"),
        "X-RapidAPI-Host": "fresh-linkedin-profile-data.p.rapidapi.com"
    }

    try:
        api_res = requests.get(api_url, headers=headers, params=querystring, timeout=30)
        api_res.raise_for_status()

        json_data = api_res.json()
        if not json_data.get('data'):
            return None, "No post data found for this profile"

        data = json_data['data'][:10]  # Limit to first 10 posts

        # Extract data
        post_urls = [item.get('post_url', '') for item in data]
        num_likes = [item.get('num_likes', 0) for item in data]
        num_comments = [item.get('num_comments', 0) for item in data]
        num_reposts = [item.get('num_reposts', 0) for item in data]

        df = pd.DataFrame({
            'Post URL': post_urls,
            'Number of Likes': num_likes,
            'Number of Comments': num_comments,
            'Number of Reposts': num_reposts,
        })

        return df, None

    except requests.exceptions.RequestException as e:
        return None, f"Failed to fetch post data: {str(e)}"
    except json.JSONDecodeError as e:
        return None, f"Failed to parse API response: {str(e)}"
    except Exception as e:
        return None, f"An unexpected error occurred: {str(e)}"

# Helper function to check if the content is from LinkedIn (valid LinkedIn URL)
def is_linkedin_content(content):
    # Check if the content is a valid LinkedIn URL
    linkedin_url_pattern = r"^(https?://)?(www\.)?linkedin\.com\/.*$" 
    linkedin_post_pattern = r"^(https?://)?(www\.)?linkedin\.com/(feed/update|posts)/.*$"
    if re.match(linkedin_post_pattern, content.strip().lower()):
        if re.match(linkedin_url_pattern, content.strip().lower()):
            return True
    return False

# === UPDATED analyze_post FUNCTION ===
def analyze_post(post_text):
    prompt = f"""Analyze this LinkedIn post and provide insights on:
    1. Sentiment and tone
    2. Content quality and engagement potential
    3. Key message effectiveness
    4. Improvement suggestions
    
    Post: {post_text}"""
    try:
        response = model.generate_content([prompt])
        return response.text if hasattr(response, "text") and response.text else "No analysis text returned from Gemini."
    except Exception as e:
        return f"Error analyzing post: {str(e)}"

# Sidebar navigation
with st.sidebar:
    choose = option_menu(
        "DASHBOARD",
        ["Profile Analysis", "Compare Profiles","Post Analyzer"],
        icons=['person', 'link', 'chat-square-text'],
        menu_icon="list",
        default_index=0,
        styles={
            "container": {"padding": "5!important"},
            "icon": {"color": "#000", "font-size": "25px"},
            "nav-link": {
                "font-size": "16px",
                "text-align": "left",
                "margin": "0px",
                "--hover-color": "#0087FF"
            },
            "nav-link-selected": {"background-color": "#0087FF"},
        }
    )

# === UPDATED Post Analyzer SECTION ===
if choose == "Post Analyzer":
    st.title("📊LinkedIn Post Analyzer")
    st.markdown("Analyze LinkedIn posts for sentiment, engagement potential, and improvement tips using Google Gemini AI.")
    
    post_text = st.text_area("Paste your LinkedIn post text here:", height=200)
    
    if st.button("Analyze"):
        if post_text.strip():
            with st.spinner("Analyzing your post..."):
                result = analyze_post(post_text)
            st.markdown("### 📌 Analysis Result")
            st.write(result)
        else:
            st.warning("Please enter a LinkedIn post text before analyzing.")

# Profile Analysis Section
if choose == "Profile Analysis":
    st.title("📝LinkedIn Profile Analysis")
    st.write("Analyze a single LinkedIn profile's performance and engagement metrics.")

    purl = st.text_input("Enter LinkedIn Profile URL:", placeholder="https://www.linkedin.com/in/profile")

    if st.button("Analyze Profile"):
        if not purl:
            st.error("Please enter a LinkedIn profile URL")
        else:
            df, error = scrapeposts(purl)
            if error:
                st.error(f"Error: {error}")
            else:
                # Calculate total metrics
                total_likes = df['Number of Likes'].sum()
                total_comments = df['Number of Comments'].sum()
                total_reposts = df['Number of Reposts'].sum()
                total_engagements = total_likes + total_comments + total_reposts

                # Engagement score calculation (same logic as comparison)
                engagement_score = (total_likes * 1) + (total_comments * 2) + (total_reposts * 1.5)

                # Display metrics
                st.subheader("Engagement Metrics")
                st.metric("Total Likes", f"{total_likes:,}")
                st.metric("Total Comments", f"{total_comments:,}")
                st.metric("Total Reposts", f"{total_reposts:,}")
                st.metric("Total Engagements", f"{total_engagements:,}")
                st.metric("Engagement Score", f"{engagement_score:.2f}")

                # Visualization
                st.subheader("Engagement Trends")
                st.line_chart(df[['Number of Likes', 'Number of Comments', 'Number of Reposts']])

                # Top Posts
                st.subheader("Top Performing Posts")
                top_posts = df.sort_values('Number of Likes', ascending=False).head(5)
                st.table(top_posts)

# Compare Profiles Section
if choose == "Compare Profiles":
    st.title("📈LinkedIn Profile Comparator")
    st.write("Compare two LinkedIn profiles' performance and engagement metrics.")

    col1, col2 = st.columns(2)
    with col1:
        purl1 = st.text_input("Enter First LinkedIn Profile URL:", placeholder="https://www.linkedin.com/in/profile1")
    with col2:
        purl2 = st.text_input("Enter Second LinkedIn Profile URL:", placeholder="https://www.linkedin.com/in/profile2")

    if st.button("Compare Profiles"):
        if not purl1 or not purl2:
            st.error("Please enter both LinkedIn profile URLs")
        else:
            df1, error1 = scrapeposts(purl1)
            df2, error2 = scrapeposts(purl2)

            if error1:
                st.error(f"Error for Profile 1: {error1}")
            if error2:
                st.error(f"Error for Profile 2: {error2}")

            if df1 is not None and df2 is not None:
                # Calculate total metrics for both profiles
                total_likes1, total_comments1, total_reposts1 = df1[['Number of Likes', 'Number of Comments', 'Number of Reposts']].sum()
                total_likes2, total_comments2, total_reposts2 = df2[['Number of Likes', 'Number of Comments', 'Number of Reposts']].sum()

                # Calculate Engagement Score (Custom Weights)
                engagement_score1 = (total_likes1 * 1) + (total_comments1 * 2) + (total_reposts1 * 1.5)
                engagement_score2 = (total_likes2 * 1) + (total_comments2 * 2) + (total_reposts2 * 1.5)

                # Display Comparison Metrics
                st.subheader("Comparison Metrics")
                metrics_df = pd.DataFrame({
                    'Metric': ['Total Likes', 'Total Comments', 'Total Reposts', 'Engagement Score'],
                    'Profile 1': [total_likes1, total_comments1, total_reposts1, engagement_score1],
                    'Profile 2': [total_likes2, total_comments2, total_reposts2, engagement_score2]
                })
                st.dataframe(metrics_df, use_container_width=True)

                # Visualization
                st.bar_chart(metrics_df.set_index('Metric').drop(['Engagement Score'], axis=0))

                # Identify the better profile
                if engagement_score1 > engagement_score2:
                    st.success("Profile 1 has a higher engagement score and is performing better.")
                elif engagement_score1 < engagement_score2:
                    st.success("Profile 2 has a higher engagement score and is performing better.")
                else:
                    st.info("Both profiles have similar engagement scores.")

                # Display recent posts for both profiles
                st.subheader("Profile 1 Recent Posts")
                st.dataframe(df1)

                st.subheader("Profile 2 Recent Posts")
                st.dataframe(df2)
