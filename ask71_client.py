"""
ASK71 API client for non-streaming requests
"""
import requests
import json
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class ASK71Response:
    """Represents a response from ASK71 API"""
    
    def __init__(self, message: str, conversation_id: str, message_id: str):
        self.message = message
        self.conversation_id = conversation_id
        self.message_id = message_id
    
    def __repr__(self):
        return f"ASK71Response(conversation_id={self.conversation_id}, message_id={self.message_id})"


class ASK71Client:
    """Client for interacting with ASK71 API"""
    
    def __init__(self, api_key: str, agent_id: str, api_url: str):
        self.api_key = api_key
        self.agent_id = agent_id
        self.api_url = api_url
        self.session = requests.Session()
        self.session.headers.update({
            "x-api-key": api_key,
            "Content-Type": "application/json"
        })
    
    def send_query(
        self, 
        query: str, 
        conversation_id: Optional[str] = None
    ) -> ASK71Response:
        """
        Send a query to ASK71 and get the response
        
        Args:
            query: User's question or message
            conversation_id: Optional conversation ID to continue existing conversation
        
        Returns:
            ASK71Response object containing the response message and metadata
        
        Raises:
            requests.exceptions.RequestException: If the request fails
            ValueError: If the response format is invalid
        """
        payload = {
            "agent_id": self.agent_id,
            "query": query,
            "stream": False,
            "is_incognito": False
        }
        
        if conversation_id:
            payload["conversation_id"] = conversation_id
        
        logger.info(f"Sending query to ASK71: {query[:50]}...")
        
        try:
            response = self.session.post(
                self.api_url,
                json=payload,
                timeout=300
            )
            response.raise_for_status()
            
            # Parse JSON response
            data = response.json()
            
            # Validate response structure
            if not isinstance(data, dict):
                raise ValueError(f"Invalid response format: expected dict, got {type(data)}")
            
            message = data.get('message')
            conv_id = data.get('conversation_id')
            msg_id = data.get('message_id')
            
            if message is None:
                raise ValueError("Response missing 'message' field")
            if conv_id is None:
                raise ValueError("Response missing 'conversation_id' field")
            if msg_id is None:
                raise ValueError("Response missing 'message_id' field")
            
            logger.info(f"Received response from ASK71: conversation_id={conv_id}, message_id={msg_id}")
            
            return ASK71Response(
                message=message,
                conversation_id=conv_id,
                message_id=msg_id
            )
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Error sending query to ASK71: {e}")
            raise
        except (json.JSONDecodeError, ValueError) as e:
            logger.error(f"Error parsing ASK71 response: {e}")
            raise

