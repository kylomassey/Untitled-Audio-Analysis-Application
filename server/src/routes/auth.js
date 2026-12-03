const express = require('express')
const asyncHandler = require('../utils/asyncHandler')
const { hash_token } = require('../services/tokenService')
const { create_session, delete_session } =  require('../models/sessions')
const { add_user, get_user_hash } = require('../models/users')
const { user_validation, verify_password, hash_password } = require('../utils/user_tools')
const requireAuth = require('../middleware/requireAuth')
const router = express.Router()
const MAX_RETRIES = 10 

function sleep(ms) { return new Promise(resolve => setTimeout(resolve, ms)); }

router.post('/logout', asyncHandler (async(req, res) => {
  const token = req.cookies.session_token
  let result = null
  let outcome = null
  let retry = 0

  if(!token) return res.status(200).json({message: "Already logged out"})

  const [,token_hash] = hash_token(token)
  
  do{
    [result, outcome] = await delete_session(token_hash)
    retry ++
    if(outcome === "connection" && retry < MAX_RETRIES) await sleep(200 * retry)
  }while(outcome === "connection" && retry < MAX_RETRIES)

  switch(outcome){
    case "null": return res.status(400).json({error: "Null value found"})
    case "connection": return res.status(500).json({error: "Database is down"})
    case "other": return res.status(500).json({ error: "Unexpected error" }) 
  }

  if(result.rowCount === 0){ 
    res.clearCookie('session_token')
    return res.status(200).json({message: "Already logged out"})
  }

  res.clearCookie('session_token')
  return res.status(200).json({message: "Logged out Successfully"})
}))

router.post('/login', asyncHandler(async(req,res) =>{
  const {username, password} = req.body
  let outcome = null
  let retry = 0
  let result = null

  if (!user_validation(username, null, password))  return res.status(401).json({error: "Invalid username or password"})

  do{
    [result, outcome] = await get_user_hash(username)
    retry ++
    if(outcome === "connection" && retry < MAX_RETRIES) await sleep(200 * retry)
  }while(outcome === "connection" && retry < MAX_RETRIES)

  switch(outcome){
    case "null": return res.status(400).json({error: "Null value found"})
    case "connection": return res.status(500).json({error: "Database is down"})
    case "other": return res.status(500).json({ error: "Unexpected error" }) 
  }

  let user = result.rows[0]

  if(result.rows.length === 0 || !(await verify_password(password, user.password_hash))) return res.status(401).json({error: "Invalid username or password"})

  let [token, token_hash] = hash_token()

  retry = 0

  do{
    [result, outcome] = await create_session(user.id, token_hash)
    retry ++
    if(outcome === "connection" && retry < MAX_RETRIES) await sleep(200 * retry)
    else if(outcome === "hash") [token, token_hash] = hash_token()
  }while((outcome === "hash" || outcome === "connection") && retry < MAX_RETRIES)

  switch(outcome){
    case "null": return res.status(400).json({error: "Null value found"})
    case "connection": return res.status(500).json({error: "Database is down"})
    case "duplicate": return res.status(400).json({error: "Other unique duplicate found"})
    case "hash": return res.status(500).json({ error: "Could not create session, please try again" })
    case "other": return res.status(500).json({ error: "Unexpected error" }) 
  }

  res.cookie('session_token', token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === 'production',
    sameSite: 'strict',
    maxAge: 1000 * 60 * 60 * 24 * 7
  });

  return res.status(200).json({message: "successful login", user: username})

}))

router.post('/register', asyncHandler (async(req, res) => {
  const { username, email, password } = req.body
  let result = false
  let reason = null
  let retry = 0

  if (!user_validation(username, email, password))  return res.status(400).json({error: "Invalid registration information"})

  const hash = await hash_password(password)

  do{
    [result, reason] = await add_user(username, email, hash)
    retry ++
    if(reason === "connection" && retry < MAX_RETRIES) await sleep(200 * retry)
  }while (reason === "connection" && retry < MAX_RETRIES)


  switch(reason){
    case "email": return res.status(400).json({error: "Duplicate email found"})
    case "username": return res.status(400).json({error: "Duplicate username found"})
    case "duplicate": return res.status(400).json({error: "Other unique duplicate found"})
    case "connection": return res.status(500).json({error: "Database is down"})
    case "null": return res.status(400).json({error: "Null value found"})
    case "success": return res.status(201).json({message: "User Created", user: username, email: email})
    default: return res.status(500).json({ error: "Unexpected error" }) 
  }
}));

router.get('/me', requireAuth, asyncHandler(async(req,res) => {
  return res.status(200).json({user: req.user})
}))
module.exports = router;