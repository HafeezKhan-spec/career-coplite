import React from 'react';

function MessageBubble({ sender, text, children }) {
  const isUser = sender === 'user';
  return (
    <div className={`chat-bubble ${isUser ? 'user' : 'bot'}`}>
      {text}
      {children}
    </div>
  );
}

export default MessageBubble;
