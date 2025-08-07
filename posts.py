"""
to get posts from 'https://dummyjson.com/posts'
"""
import requests


def get_posts():
    response = requests.get('https://dummyjson.com/posts')
    posts = response.json()
    post = []
    for n in range(6):
        post.append({"id": posts['posts'][n]['id'],
                     "title": posts['posts'][n]['title'],
                     "body": posts['posts'][n]['body'], })
        return post
