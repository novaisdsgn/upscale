(()=>{
 let seq=0;
 const calls=new Map();
 window.tucanoReply=(id,value)=>{
   const resolve=calls.get(id);
   if(resolve){calls.delete(id);resolve(value);}
 };
 window.tucano={api:new Proxy({},{
   get(_,method){return (...args)=>new Promise((resolve,reject)=>{
     const id=++seq;
     calls.set(id,resolve);
     try {window.ipc.postMessage(JSON.stringify({id,method,args}));}
     catch(e){calls.delete(id);reject(e);}
   });}
 })};
})();
