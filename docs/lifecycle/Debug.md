# Debug

Three tests initially failed because manually appended DNS records bypassed the message index used for CNAME resolution. Serializing and parsing the synthetic packet builds the same index as a received answer. The original assertions then passed.
