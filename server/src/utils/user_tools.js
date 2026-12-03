const argon2 = require('argon2')
const password_regex = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z\d]).{8,128}$/
const user_regex = /^[A-Za-z0-9_-]{6,255}$/
const email_regex = /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,255}$/i

function user_validation(username = null, email = null, password = null){
    if(password && !password_regex.test(password)) return false
    if(username && !user_regex.test(username)) return false
    if(email && !email_regex.test(email)) return false
    return true
}

async function verify_password(password, hash){
  return await argon2.verify(hash, password)
}

async function hash_password(password){
  const hash = await argon2.hash(password)
  return hash
}

module.exports = { user_validation, verify_password, hash_password } 