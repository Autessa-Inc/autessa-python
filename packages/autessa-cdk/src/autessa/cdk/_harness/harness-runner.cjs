"use strict";
var __create = Object.create;
var __defProp = Object.defineProperty;
var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __getProtoOf = Object.getPrototypeOf;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __esm = (fn, res, err) => function __init() {
  if (err) throw err[0];
  try {
    return fn && (res = (0, fn[__getOwnPropNames(fn)[0]])(fn = 0)), res;
  } catch (e) {
    throw err = [e], e;
  }
};
var __commonJS = (cb, mod) => function __require() {
  try {
    return mod || (0, cb[__getOwnPropNames(cb)[0]])((mod = { exports: {} }).exports, mod), mod.exports;
  } catch (e) {
    throw mod = 0, e;
  }
};
var __export = (target, all) => {
  for (var name in all)
    __defProp(target, name, { get: all[name], enumerable: true });
};
var __copyProps = (to, from, except, desc) => {
  if (from && typeof from === "object" || typeof from === "function") {
    for (let key of __getOwnPropNames(from))
      if (!__hasOwnProp.call(to, key) && key !== except)
        __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
  }
  return to;
};
var __toESM = (mod, isNodeMode, target) => (target = mod != null ? __create(__getProtoOf(mod)) : {}, __copyProps(
  // If the importer is in node compatibility mode or this is not an ESM
  // file that has been converted to a CommonJS file using a Babel-
  // compatible transform (i.e. "__esModule" has not been set), then set
  // "default" to the CommonJS "module.exports" for node compatibility.
  isNodeMode || !mod || !mod.__esModule ? __defProp(target, "default", { value: mod, enumerable: true }) : target,
  mod
));

// ../../node_modules/tsup/assets/cjs_shims.js
var getImportMetaUrl, importMetaUrl;
var init_cjs_shims = __esm({
  "../../node_modules/tsup/assets/cjs_shims.js"() {
    "use strict";
    getImportMetaUrl = () => typeof document === "undefined" ? new URL(`file:${__filename}`).href : document.currentScript && document.currentScript.tagName.toUpperCase() === "SCRIPT" ? document.currentScript.src : new URL("main.js", document.baseURI).href;
    importMetaUrl = /* @__PURE__ */ getImportMetaUrl();
  }
});

// ../../node_modules/yaml/dist/nodes/identity.js
var require_identity = __commonJS({
  "../../node_modules/yaml/dist/nodes/identity.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var ALIAS = /* @__PURE__ */ Symbol.for("yaml.alias");
    var DOC = /* @__PURE__ */ Symbol.for("yaml.document");
    var MAP = /* @__PURE__ */ Symbol.for("yaml.map");
    var PAIR = /* @__PURE__ */ Symbol.for("yaml.pair");
    var SCALAR = /* @__PURE__ */ Symbol.for("yaml.scalar");
    var SEQ = /* @__PURE__ */ Symbol.for("yaml.seq");
    var NODE_TYPE = /* @__PURE__ */ Symbol.for("yaml.node.type");
    var isAlias = (node) => !!node && typeof node === "object" && node[NODE_TYPE] === ALIAS;
    var isDocument = (node) => !!node && typeof node === "object" && node[NODE_TYPE] === DOC;
    var isMap = (node) => !!node && typeof node === "object" && node[NODE_TYPE] === MAP;
    var isPair = (node) => !!node && typeof node === "object" && node[NODE_TYPE] === PAIR;
    var isScalar = (node) => !!node && typeof node === "object" && node[NODE_TYPE] === SCALAR;
    var isSeq = (node) => !!node && typeof node === "object" && node[NODE_TYPE] === SEQ;
    function isCollection(node) {
      if (node && typeof node === "object")
        switch (node[NODE_TYPE]) {
          case MAP:
          case SEQ:
            return true;
        }
      return false;
    }
    function isNode(node) {
      if (node && typeof node === "object")
        switch (node[NODE_TYPE]) {
          case ALIAS:
          case MAP:
          case SCALAR:
          case SEQ:
            return true;
        }
      return false;
    }
    var hasAnchor = (node) => (isScalar(node) || isCollection(node)) && !!node.anchor;
    exports2.ALIAS = ALIAS;
    exports2.DOC = DOC;
    exports2.MAP = MAP;
    exports2.NODE_TYPE = NODE_TYPE;
    exports2.PAIR = PAIR;
    exports2.SCALAR = SCALAR;
    exports2.SEQ = SEQ;
    exports2.hasAnchor = hasAnchor;
    exports2.isAlias = isAlias;
    exports2.isCollection = isCollection;
    exports2.isDocument = isDocument;
    exports2.isMap = isMap;
    exports2.isNode = isNode;
    exports2.isPair = isPair;
    exports2.isScalar = isScalar;
    exports2.isSeq = isSeq;
  }
});

// ../../node_modules/yaml/dist/visit.js
var require_visit = __commonJS({
  "../../node_modules/yaml/dist/visit.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var BREAK = /* @__PURE__ */ Symbol("break visit");
    var SKIP = /* @__PURE__ */ Symbol("skip children");
    var REMOVE = /* @__PURE__ */ Symbol("remove node");
    function visit(node, visitor) {
      const visitor_ = initVisitor(visitor);
      if (identity.isDocument(node)) {
        const cd = visit_(null, node.contents, visitor_, Object.freeze([node]));
        if (cd === REMOVE)
          node.contents = null;
      } else
        visit_(null, node, visitor_, Object.freeze([]));
    }
    visit.BREAK = BREAK;
    visit.SKIP = SKIP;
    visit.REMOVE = REMOVE;
    function visit_(key, node, visitor, path) {
      const ctrl = callVisitor(key, node, visitor, path);
      if (identity.isNode(ctrl) || identity.isPair(ctrl)) {
        replaceNode(key, path, ctrl);
        return visit_(key, ctrl, visitor, path);
      }
      if (typeof ctrl !== "symbol") {
        if (identity.isCollection(node)) {
          path = Object.freeze(path.concat(node));
          for (let i = 0; i < node.items.length; ++i) {
            const ci = visit_(i, node.items[i], visitor, path);
            if (typeof ci === "number")
              i = ci - 1;
            else if (ci === BREAK)
              return BREAK;
            else if (ci === REMOVE) {
              node.items.splice(i, 1);
              i -= 1;
            }
          }
        } else if (identity.isPair(node)) {
          path = Object.freeze(path.concat(node));
          const ck = visit_("key", node.key, visitor, path);
          if (ck === BREAK)
            return BREAK;
          else if (ck === REMOVE)
            node.key = null;
          const cv = visit_("value", node.value, visitor, path);
          if (cv === BREAK)
            return BREAK;
          else if (cv === REMOVE)
            node.value = null;
        }
      }
      return ctrl;
    }
    async function visitAsync(node, visitor) {
      const visitor_ = initVisitor(visitor);
      if (identity.isDocument(node)) {
        const cd = await visitAsync_(null, node.contents, visitor_, Object.freeze([node]));
        if (cd === REMOVE)
          node.contents = null;
      } else
        await visitAsync_(null, node, visitor_, Object.freeze([]));
    }
    visitAsync.BREAK = BREAK;
    visitAsync.SKIP = SKIP;
    visitAsync.REMOVE = REMOVE;
    async function visitAsync_(key, node, visitor, path) {
      const ctrl = await callVisitor(key, node, visitor, path);
      if (identity.isNode(ctrl) || identity.isPair(ctrl)) {
        replaceNode(key, path, ctrl);
        return visitAsync_(key, ctrl, visitor, path);
      }
      if (typeof ctrl !== "symbol") {
        if (identity.isCollection(node)) {
          path = Object.freeze(path.concat(node));
          for (let i = 0; i < node.items.length; ++i) {
            const ci = await visitAsync_(i, node.items[i], visitor, path);
            if (typeof ci === "number")
              i = ci - 1;
            else if (ci === BREAK)
              return BREAK;
            else if (ci === REMOVE) {
              node.items.splice(i, 1);
              i -= 1;
            }
          }
        } else if (identity.isPair(node)) {
          path = Object.freeze(path.concat(node));
          const ck = await visitAsync_("key", node.key, visitor, path);
          if (ck === BREAK)
            return BREAK;
          else if (ck === REMOVE)
            node.key = null;
          const cv = await visitAsync_("value", node.value, visitor, path);
          if (cv === BREAK)
            return BREAK;
          else if (cv === REMOVE)
            node.value = null;
        }
      }
      return ctrl;
    }
    function initVisitor(visitor) {
      if (typeof visitor === "object" && (visitor.Collection || visitor.Node || visitor.Value)) {
        return Object.assign({
          Alias: visitor.Node,
          Map: visitor.Node,
          Scalar: visitor.Node,
          Seq: visitor.Node
        }, visitor.Value && {
          Map: visitor.Value,
          Scalar: visitor.Value,
          Seq: visitor.Value
        }, visitor.Collection && {
          Map: visitor.Collection,
          Seq: visitor.Collection
        }, visitor);
      }
      return visitor;
    }
    function callVisitor(key, node, visitor, path) {
      if (typeof visitor === "function")
        return visitor(key, node, path);
      if (identity.isMap(node))
        return visitor.Map?.(key, node, path);
      if (identity.isSeq(node))
        return visitor.Seq?.(key, node, path);
      if (identity.isPair(node))
        return visitor.Pair?.(key, node, path);
      if (identity.isScalar(node))
        return visitor.Scalar?.(key, node, path);
      if (identity.isAlias(node))
        return visitor.Alias?.(key, node, path);
      return void 0;
    }
    function replaceNode(key, path, node) {
      const parent = path[path.length - 1];
      if (identity.isCollection(parent)) {
        parent.items[key] = node;
      } else if (identity.isPair(parent)) {
        if (key === "key")
          parent.key = node;
        else
          parent.value = node;
      } else if (identity.isDocument(parent)) {
        parent.contents = node;
      } else {
        const pt = identity.isAlias(parent) ? "alias" : "scalar";
        throw new Error(`Cannot replace node with ${pt} parent`);
      }
    }
    exports2.visit = visit;
    exports2.visitAsync = visitAsync;
  }
});

// ../../node_modules/yaml/dist/doc/directives.js
var require_directives = __commonJS({
  "../../node_modules/yaml/dist/doc/directives.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var visit = require_visit();
    var escapeChars = {
      "!": "%21",
      ",": "%2C",
      "[": "%5B",
      "]": "%5D",
      "{": "%7B",
      "}": "%7D"
    };
    var escapeTagName = (tn) => tn.replace(/[!,[\]{}]/g, (ch) => escapeChars[ch]);
    var Directives = class _Directives {
      constructor(yaml, tags) {
        this.docStart = null;
        this.docEnd = false;
        this.yaml = Object.assign({}, _Directives.defaultYaml, yaml);
        this.tags = Object.assign({}, _Directives.defaultTags, tags);
      }
      clone() {
        const copy = new _Directives(this.yaml, this.tags);
        copy.docStart = this.docStart;
        return copy;
      }
      /**
       * During parsing, get a Directives instance for the current document and
       * update the stream state according to the current version's spec.
       */
      atDocument() {
        const res = new _Directives(this.yaml, this.tags);
        switch (this.yaml.version) {
          case "1.1":
            this.atNextDocument = true;
            break;
          case "1.2":
            this.atNextDocument = false;
            this.yaml = {
              explicit: _Directives.defaultYaml.explicit,
              version: "1.2"
            };
            this.tags = Object.assign({}, _Directives.defaultTags);
            break;
        }
        return res;
      }
      /**
       * @param onError - May be called even if the action was successful
       * @returns `true` on success
       */
      add(line, onError2) {
        if (this.atNextDocument) {
          this.yaml = { explicit: _Directives.defaultYaml.explicit, version: "1.1" };
          this.tags = Object.assign({}, _Directives.defaultTags);
          this.atNextDocument = false;
        }
        const parts = line.trim().split(/[ \t]+/);
        const name = parts.shift();
        switch (name) {
          case "%TAG": {
            if (parts.length !== 2) {
              onError2(0, "%TAG directive should contain exactly two parts");
              if (parts.length < 2)
                return false;
            }
            const [handle, prefix] = parts;
            this.tags[handle] = prefix;
            return true;
          }
          case "%YAML": {
            this.yaml.explicit = true;
            if (parts.length !== 1) {
              onError2(0, "%YAML directive should contain exactly one part");
              return false;
            }
            const [version] = parts;
            if (version === "1.1" || version === "1.2") {
              this.yaml.version = version;
              return true;
            } else {
              const isValid = /^\d+\.\d+$/.test(version);
              onError2(6, `Unsupported YAML version ${version}`, isValid);
              return false;
            }
          }
          default:
            onError2(0, `Unknown directive ${name}`, true);
            return false;
        }
      }
      /**
       * Resolves a tag, matching handles to those defined in %TAG directives.
       *
       * @returns Resolved tag, which may also be the non-specific tag `'!'` or a
       *   `'!local'` tag, or `null` if unresolvable.
       */
      tagName(source, onError2) {
        if (source === "!")
          return "!";
        if (source[0] !== "!") {
          onError2(`Not a valid tag: ${source}`);
          return null;
        }
        if (source[1] === "<") {
          const verbatim = source.slice(2, -1);
          if (verbatim === "!" || verbatim === "!!") {
            onError2(`Verbatim tags aren't resolved, so ${source} is invalid.`);
            return null;
          }
          if (source[source.length - 1] !== ">")
            onError2("Verbatim tags must end with a >");
          return verbatim;
        }
        const [, handle, suffix] = source.match(/^(.*!)([^!]*)$/s);
        if (!suffix)
          onError2(`The ${source} tag has no suffix`);
        const prefix = this.tags[handle];
        if (prefix) {
          try {
            return prefix + decodeURIComponent(suffix);
          } catch (error) {
            onError2(String(error));
            return null;
          }
        }
        if (handle === "!")
          return source;
        onError2(`Could not resolve tag: ${source}`);
        return null;
      }
      /**
       * Given a fully resolved tag, returns its printable string form,
       * taking into account current tag prefixes and defaults.
       */
      tagString(tag) {
        for (const [handle, prefix] of Object.entries(this.tags)) {
          if (tag.startsWith(prefix))
            return handle + escapeTagName(tag.substring(prefix.length));
        }
        return tag[0] === "!" ? tag : `!<${tag}>`;
      }
      toString(doc) {
        const lines = this.yaml.explicit ? [`%YAML ${this.yaml.version || "1.2"}`] : [];
        const tagEntries = Object.entries(this.tags);
        let tagNames;
        if (doc && tagEntries.length > 0 && identity.isNode(doc.contents)) {
          const tags = {};
          visit.visit(doc.contents, (_key, node) => {
            if (identity.isNode(node) && node.tag)
              tags[node.tag] = true;
          });
          tagNames = Object.keys(tags);
        } else
          tagNames = [];
        for (const [handle, prefix] of tagEntries) {
          if (handle === "!!" && prefix === "tag:yaml.org,2002:")
            continue;
          if (!doc || tagNames.some((tn) => tn.startsWith(prefix)))
            lines.push(`%TAG ${handle} ${prefix}`);
        }
        return lines.join("\n");
      }
    };
    Directives.defaultYaml = { explicit: false, version: "1.2" };
    Directives.defaultTags = { "!!": "tag:yaml.org,2002:" };
    exports2.Directives = Directives;
  }
});

// ../../node_modules/yaml/dist/doc/anchors.js
var require_anchors = __commonJS({
  "../../node_modules/yaml/dist/doc/anchors.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var visit = require_visit();
    function anchorIsValid(anchor) {
      if (/[\x00-\x19\s,[\]{}]/.test(anchor)) {
        const sa = JSON.stringify(anchor);
        const msg = `Anchor must not contain whitespace or control characters: ${sa}`;
        throw new Error(msg);
      }
      return true;
    }
    function anchorNames(root) {
      const anchors = /* @__PURE__ */ new Set();
      visit.visit(root, {
        Value(_key, node) {
          if (node.anchor)
            anchors.add(node.anchor);
        }
      });
      return anchors;
    }
    function findNewAnchor(prefix, exclude) {
      for (let i = 1; true; ++i) {
        const name = `${prefix}${i}`;
        if (!exclude.has(name))
          return name;
      }
    }
    function createNodeAnchors(doc, prefix) {
      const aliasObjects = [];
      const sourceObjects = /* @__PURE__ */ new Map();
      let prevAnchors = null;
      return {
        onAnchor: (source) => {
          aliasObjects.push(source);
          prevAnchors ?? (prevAnchors = anchorNames(doc));
          const anchor = findNewAnchor(prefix, prevAnchors);
          prevAnchors.add(anchor);
          return anchor;
        },
        /**
         * With circular references, the source node is only resolved after all
         * of its child nodes are. This is why anchors are set only after all of
         * the nodes have been created.
         */
        setAnchors: () => {
          for (const source of aliasObjects) {
            const ref = sourceObjects.get(source);
            if (typeof ref === "object" && ref.anchor && (identity.isScalar(ref.node) || identity.isCollection(ref.node))) {
              ref.node.anchor = ref.anchor;
            } else {
              const error = new Error("Failed to resolve repeated object (this should not happen)");
              error.source = source;
              throw error;
            }
          }
        },
        sourceObjects
      };
    }
    exports2.anchorIsValid = anchorIsValid;
    exports2.anchorNames = anchorNames;
    exports2.createNodeAnchors = createNodeAnchors;
    exports2.findNewAnchor = findNewAnchor;
  }
});

// ../../node_modules/yaml/dist/doc/applyReviver.js
var require_applyReviver = __commonJS({
  "../../node_modules/yaml/dist/doc/applyReviver.js"(exports2) {
    "use strict";
    init_cjs_shims();
    function applyReviver(reviver, obj, key, val) {
      if (val && typeof val === "object") {
        if (Array.isArray(val)) {
          for (let i = 0, len = val.length; i < len; ++i) {
            const v0 = val[i];
            const v1 = applyReviver(reviver, val, String(i), v0);
            if (v1 === void 0)
              delete val[i];
            else if (v1 !== v0)
              val[i] = v1;
          }
        } else if (val instanceof Map) {
          for (const k of Array.from(val.keys())) {
            const v0 = val.get(k);
            const v1 = applyReviver(reviver, val, k, v0);
            if (v1 === void 0)
              val.delete(k);
            else if (v1 !== v0)
              val.set(k, v1);
          }
        } else if (val instanceof Set) {
          for (const v0 of Array.from(val)) {
            const v1 = applyReviver(reviver, val, v0, v0);
            if (v1 === void 0)
              val.delete(v0);
            else if (v1 !== v0) {
              val.delete(v0);
              val.add(v1);
            }
          }
        } else {
          for (const [k, v0] of Object.entries(val)) {
            const v1 = applyReviver(reviver, val, k, v0);
            if (v1 === void 0)
              delete val[k];
            else if (v1 !== v0)
              val[k] = v1;
          }
        }
      }
      return reviver.call(obj, key, val);
    }
    exports2.applyReviver = applyReviver;
  }
});

// ../../node_modules/yaml/dist/nodes/toJS.js
var require_toJS = __commonJS({
  "../../node_modules/yaml/dist/nodes/toJS.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    function toJS(value, arg2, ctx) {
      if (Array.isArray(value))
        return value.map((v, i) => toJS(v, String(i), ctx));
      if (value && typeof value.toJSON === "function") {
        if (!ctx || !identity.hasAnchor(value))
          return value.toJSON(arg2, ctx);
        const data = { aliasCount: 0, count: 1, res: void 0 };
        ctx.anchors.set(value, data);
        ctx.onCreate = (res2) => {
          data.res = res2;
          delete ctx.onCreate;
        };
        const res = value.toJSON(arg2, ctx);
        if (ctx.onCreate)
          ctx.onCreate(res);
        return res;
      }
      if (typeof value === "bigint" && !ctx?.keep)
        return Number(value);
      return value;
    }
    exports2.toJS = toJS;
  }
});

// ../../node_modules/yaml/dist/nodes/Node.js
var require_Node = __commonJS({
  "../../node_modules/yaml/dist/nodes/Node.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var applyReviver = require_applyReviver();
    var identity = require_identity();
    var toJS = require_toJS();
    var NodeBase = class {
      constructor(type) {
        Object.defineProperty(this, identity.NODE_TYPE, { value: type });
      }
      /** Create a copy of this node.  */
      clone() {
        const copy = Object.create(Object.getPrototypeOf(this), Object.getOwnPropertyDescriptors(this));
        if (this.range)
          copy.range = this.range.slice();
        return copy;
      }
      /** A plain JavaScript representation of this node. */
      toJS(doc, { mapAsMap, maxAliasCount, onAnchor, reviver } = {}) {
        if (!identity.isDocument(doc))
          throw new TypeError("A document argument is required");
        const ctx = {
          anchors: /* @__PURE__ */ new Map(),
          doc,
          keep: true,
          mapAsMap: mapAsMap === true,
          mapKeyWarned: false,
          maxAliasCount: typeof maxAliasCount === "number" ? maxAliasCount : 100
        };
        const res = toJS.toJS(this, "", ctx);
        if (typeof onAnchor === "function")
          for (const { count, res: res2 } of ctx.anchors.values())
            onAnchor(res2, count);
        return typeof reviver === "function" ? applyReviver.applyReviver(reviver, { "": res }, "", res) : res;
      }
    };
    exports2.NodeBase = NodeBase;
  }
});

// ../../node_modules/yaml/dist/nodes/Alias.js
var require_Alias = __commonJS({
  "../../node_modules/yaml/dist/nodes/Alias.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var anchors = require_anchors();
    var visit = require_visit();
    var identity = require_identity();
    var Node = require_Node();
    var toJS = require_toJS();
    var Alias = class extends Node.NodeBase {
      constructor(source) {
        super(identity.ALIAS);
        this.source = source;
        Object.defineProperty(this, "tag", {
          set() {
            throw new Error("Alias nodes cannot have tags");
          }
        });
      }
      /**
       * Resolve the value of this alias within `doc`, finding the last
       * instance of the `source` anchor before this node.
       */
      resolve(doc, ctx) {
        if (ctx?.maxAliasCount === 0)
          throw new ReferenceError("Alias resolution is disabled");
        let nodes;
        if (ctx?.aliasResolveCache) {
          nodes = ctx.aliasResolveCache;
        } else {
          nodes = [];
          visit.visit(doc, {
            Node: (_key, node) => {
              if (identity.isAlias(node) || identity.hasAnchor(node))
                nodes.push(node);
            }
          });
          if (ctx)
            ctx.aliasResolveCache = nodes;
        }
        let found = void 0;
        for (const node of nodes) {
          if (node === this)
            break;
          if (node.anchor === this.source)
            found = node;
        }
        if (found && ctx) {
          const { anchors: anchors2, doc: doc2, maxAliasCount } = ctx;
          let data = anchors2.get(found);
          if (!data) {
            toJS.toJS(found, null, ctx);
            data = anchors2.get(found);
          }
          if (data?.res === void 0) {
            const msg = "This should not happen: Alias anchor was not resolved?";
            throw new ReferenceError(msg);
          }
          if (maxAliasCount >= 0) {
            data.count += 1;
            if (data.aliasCount === 0)
              data.aliasCount = getAliasCount(doc2, found, anchors2);
            if (data.count * data.aliasCount > maxAliasCount) {
              const msg = "Excessive alias count indicates a resource exhaustion attack";
              throw new ReferenceError(msg);
            }
          }
        }
        return found;
      }
      toJSON(_arg, ctx) {
        if (!ctx)
          return { source: this.source };
        const source = this.resolve(ctx.doc, ctx);
        if (!source) {
          const msg = `Unresolved alias (the anchor must be set before the alias): ${this.source}`;
          throw new ReferenceError(msg);
        }
        return ctx.anchors.get(source).res;
      }
      toString(ctx, _onComment, _onChompKeep) {
        const src = `*${this.source}`;
        if (ctx) {
          anchors.anchorIsValid(this.source);
          if (ctx.options.verifyAliasOrder && !ctx.anchors.has(this.source)) {
            const msg = `Unresolved alias (the anchor must be set before the alias): ${this.source}`;
            throw new Error(msg);
          }
          if (ctx.implicitKey)
            return `${src} `;
        }
        return src;
      }
    };
    function getAliasCount(doc, node, anchors2) {
      if (identity.isAlias(node)) {
        const source = node.resolve(doc);
        const anchor = anchors2 && source && anchors2.get(source);
        return anchor ? anchor.count * anchor.aliasCount : 0;
      } else if (identity.isCollection(node)) {
        let count = 0;
        for (const item of node.items) {
          const c = getAliasCount(doc, item, anchors2);
          if (c > count)
            count = c;
        }
        return count;
      } else if (identity.isPair(node)) {
        const kc = getAliasCount(doc, node.key, anchors2);
        const vc = getAliasCount(doc, node.value, anchors2);
        return Math.max(kc, vc);
      }
      return 1;
    }
    exports2.Alias = Alias;
  }
});

// ../../node_modules/yaml/dist/nodes/Scalar.js
var require_Scalar = __commonJS({
  "../../node_modules/yaml/dist/nodes/Scalar.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var Node = require_Node();
    var toJS = require_toJS();
    var isScalarValue = (value) => !value || typeof value !== "function" && typeof value !== "object";
    var Scalar = class extends Node.NodeBase {
      constructor(value) {
        super(identity.SCALAR);
        this.value = value;
      }
      toJSON(arg2, ctx) {
        return ctx?.keep ? this.value : toJS.toJS(this.value, arg2, ctx);
      }
      toString() {
        return String(this.value);
      }
    };
    Scalar.BLOCK_FOLDED = "BLOCK_FOLDED";
    Scalar.BLOCK_LITERAL = "BLOCK_LITERAL";
    Scalar.PLAIN = "PLAIN";
    Scalar.QUOTE_DOUBLE = "QUOTE_DOUBLE";
    Scalar.QUOTE_SINGLE = "QUOTE_SINGLE";
    exports2.Scalar = Scalar;
    exports2.isScalarValue = isScalarValue;
  }
});

// ../../node_modules/yaml/dist/doc/createNode.js
var require_createNode = __commonJS({
  "../../node_modules/yaml/dist/doc/createNode.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var Alias = require_Alias();
    var identity = require_identity();
    var Scalar = require_Scalar();
    var defaultTagPrefix = "tag:yaml.org,2002:";
    function findTagObject(value, tagName, tags) {
      if (tagName) {
        const match = tags.filter((t) => t.tag === tagName);
        const tagObj = match.find((t) => !t.format) ?? match[0];
        if (!tagObj)
          throw new Error(`Tag ${tagName} not found`);
        return tagObj;
      }
      return tags.find((t) => t.identify?.(value) && !t.format);
    }
    function createNode(value, tagName, ctx) {
      if (identity.isDocument(value))
        value = value.contents;
      if (identity.isNode(value))
        return value;
      if (identity.isPair(value)) {
        const map = ctx.schema[identity.MAP].createNode?.(ctx.schema, null, ctx);
        map.items.push(value);
        return map;
      }
      if (value instanceof String || value instanceof Number || value instanceof Boolean || typeof BigInt !== "undefined" && value instanceof BigInt) {
        value = value.valueOf();
      }
      const { aliasDuplicateObjects, onAnchor, onTagObj, schema, sourceObjects } = ctx;
      let ref = void 0;
      if (aliasDuplicateObjects && value && typeof value === "object") {
        ref = sourceObjects.get(value);
        if (ref) {
          ref.anchor ?? (ref.anchor = onAnchor(value));
          return new Alias.Alias(ref.anchor);
        } else {
          ref = { anchor: null, node: null };
          sourceObjects.set(value, ref);
        }
      }
      if (tagName?.startsWith("!!"))
        tagName = defaultTagPrefix + tagName.slice(2);
      let tagObj = findTagObject(value, tagName, schema.tags);
      if (!tagObj) {
        if (value && typeof value.toJSON === "function") {
          value = value.toJSON();
        }
        if (!value || typeof value !== "object") {
          const node2 = new Scalar.Scalar(value);
          if (ref)
            ref.node = node2;
          return node2;
        }
        tagObj = value instanceof Map ? schema[identity.MAP] : Symbol.iterator in Object(value) ? schema[identity.SEQ] : schema[identity.MAP];
      }
      if (onTagObj) {
        onTagObj(tagObj);
        delete ctx.onTagObj;
      }
      const node = tagObj?.createNode ? tagObj.createNode(ctx.schema, value, ctx) : typeof tagObj?.nodeClass?.from === "function" ? tagObj.nodeClass.from(ctx.schema, value, ctx) : new Scalar.Scalar(value);
      if (tagName)
        node.tag = tagName;
      else if (!tagObj.default)
        node.tag = tagObj.tag;
      if (ref)
        ref.node = node;
      return node;
    }
    exports2.createNode = createNode;
  }
});

// ../../node_modules/yaml/dist/nodes/Collection.js
var require_Collection = __commonJS({
  "../../node_modules/yaml/dist/nodes/Collection.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var createNode = require_createNode();
    var identity = require_identity();
    var Node = require_Node();
    function collectionFromPath(schema, path, value) {
      let v = value;
      for (let i = path.length - 1; i >= 0; --i) {
        const k = path[i];
        if (typeof k === "number" && Number.isInteger(k) && k >= 0) {
          const a = [];
          a[k] = v;
          v = a;
        } else {
          v = /* @__PURE__ */ new Map([[k, v]]);
        }
      }
      return createNode.createNode(v, void 0, {
        aliasDuplicateObjects: false,
        keepUndefined: false,
        onAnchor: () => {
          throw new Error("This should not happen, please report a bug.");
        },
        schema,
        sourceObjects: /* @__PURE__ */ new Map()
      });
    }
    var isEmptyPath = (path) => path == null || typeof path === "object" && !!path[Symbol.iterator]().next().done;
    var Collection = class extends Node.NodeBase {
      constructor(type, schema) {
        super(type);
        Object.defineProperty(this, "schema", {
          value: schema,
          configurable: true,
          enumerable: false,
          writable: true
        });
      }
      /**
       * Create a copy of this collection.
       *
       * @param schema - If defined, overwrites the original's schema
       */
      clone(schema) {
        const copy = Object.create(Object.getPrototypeOf(this), Object.getOwnPropertyDescriptors(this));
        if (schema)
          copy.schema = schema;
        copy.items = copy.items.map((it) => identity.isNode(it) || identity.isPair(it) ? it.clone(schema) : it);
        if (this.range)
          copy.range = this.range.slice();
        return copy;
      }
      /**
       * Adds a value to the collection. For `!!map` and `!!omap` the value must
       * be a Pair instance or a `{ key, value }` object, which may not have a key
       * that already exists in the map.
       */
      addIn(path, value) {
        if (isEmptyPath(path))
          this.add(value);
        else {
          const [key, ...rest] = path;
          const node = this.get(key, true);
          if (identity.isCollection(node))
            node.addIn(rest, value);
          else if (node === void 0 && this.schema)
            this.set(key, collectionFromPath(this.schema, rest, value));
          else
            throw new Error(`Expected YAML collection at ${key}. Remaining path: ${rest}`);
        }
      }
      /**
       * Removes a value from the collection.
       * @returns `true` if the item was found and removed.
       */
      deleteIn(path) {
        const [key, ...rest] = path;
        if (rest.length === 0)
          return this.delete(key);
        const node = this.get(key, true);
        if (identity.isCollection(node))
          return node.deleteIn(rest);
        else
          throw new Error(`Expected YAML collection at ${key}. Remaining path: ${rest}`);
      }
      /**
       * Returns item at `key`, or `undefined` if not found. By default unwraps
       * scalar values from their surrounding node; to disable set `keepScalar` to
       * `true` (collections are always returned intact).
       */
      getIn(path, keepScalar) {
        const [key, ...rest] = path;
        const node = this.get(key, true);
        if (rest.length === 0)
          return !keepScalar && identity.isScalar(node) ? node.value : node;
        else
          return identity.isCollection(node) ? node.getIn(rest, keepScalar) : void 0;
      }
      hasAllNullValues(allowScalar) {
        return this.items.every((node) => {
          if (!identity.isPair(node))
            return false;
          const n = node.value;
          return n == null || allowScalar && identity.isScalar(n) && n.value == null && !n.commentBefore && !n.comment && !n.tag;
        });
      }
      /**
       * Checks if the collection includes a value with the key `key`.
       */
      hasIn(path) {
        const [key, ...rest] = path;
        if (rest.length === 0)
          return this.has(key);
        const node = this.get(key, true);
        return identity.isCollection(node) ? node.hasIn(rest) : false;
      }
      /**
       * Sets a value in this collection. For `!!set`, `value` needs to be a
       * boolean to add/remove the item from the set.
       */
      setIn(path, value) {
        const [key, ...rest] = path;
        if (rest.length === 0) {
          this.set(key, value);
        } else {
          const node = this.get(key, true);
          if (identity.isCollection(node))
            node.setIn(rest, value);
          else if (node === void 0 && this.schema)
            this.set(key, collectionFromPath(this.schema, rest, value));
          else
            throw new Error(`Expected YAML collection at ${key}. Remaining path: ${rest}`);
        }
      }
    };
    exports2.Collection = Collection;
    exports2.collectionFromPath = collectionFromPath;
    exports2.isEmptyPath = isEmptyPath;
  }
});

// ../../node_modules/yaml/dist/stringify/stringifyComment.js
var require_stringifyComment = __commonJS({
  "../../node_modules/yaml/dist/stringify/stringifyComment.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var stringifyComment = (str2) => str2.replace(/^(?!$)(?: $)?/gm, "#");
    function indentComment(comment, indent) {
      if (/^\n+$/.test(comment))
        return comment.substring(1);
      return indent ? comment.replace(/^(?! *$)/gm, indent) : comment;
    }
    var lineComment = (str2, indent, comment) => str2.endsWith("\n") ? indentComment(comment, indent) : comment.includes("\n") ? "\n" + indentComment(comment, indent) : (str2.endsWith(" ") ? "" : " ") + comment;
    exports2.indentComment = indentComment;
    exports2.lineComment = lineComment;
    exports2.stringifyComment = stringifyComment;
  }
});

// ../../node_modules/yaml/dist/stringify/foldFlowLines.js
var require_foldFlowLines = __commonJS({
  "../../node_modules/yaml/dist/stringify/foldFlowLines.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var FOLD_FLOW = "flow";
    var FOLD_BLOCK = "block";
    var FOLD_QUOTED = "quoted";
    function foldFlowLines(text, indent, mode = "flow", { indentAtStart, lineWidth = 80, minContentWidth = 20, onFold, onOverflow } = {}) {
      if (!lineWidth || lineWidth < 0)
        return text;
      if (lineWidth < minContentWidth)
        minContentWidth = 0;
      const endStep = Math.max(1 + minContentWidth, 1 + lineWidth - indent.length);
      if (text.length <= endStep)
        return text;
      const folds = [];
      const escapedFolds = {};
      let end = lineWidth - indent.length;
      if (typeof indentAtStart === "number") {
        if (indentAtStart > lineWidth - Math.max(2, minContentWidth))
          folds.push(0);
        else
          end = lineWidth - indentAtStart;
      }
      let split = void 0;
      let prev = void 0;
      let overflow = false;
      let i = -1;
      let escStart = -1;
      let escEnd = -1;
      if (mode === FOLD_BLOCK) {
        i = consumeMoreIndentedLines(text, i, indent.length);
        if (i !== -1)
          end = i + endStep;
      }
      for (let ch; ch = text[i += 1]; ) {
        if (mode === FOLD_QUOTED && ch === "\\") {
          escStart = i;
          switch (text[i + 1]) {
            case "x":
              i += 3;
              break;
            case "u":
              i += 5;
              break;
            case "U":
              i += 9;
              break;
            default:
              i += 1;
          }
          escEnd = i;
        }
        if (ch === "\n") {
          if (mode === FOLD_BLOCK)
            i = consumeMoreIndentedLines(text, i, indent.length);
          end = i + indent.length + endStep;
          split = void 0;
        } else {
          if (ch === " " && prev && prev !== " " && prev !== "\n" && prev !== "	") {
            const next = text[i + 1];
            if (next && next !== " " && next !== "\n" && next !== "	")
              split = i;
          }
          if (i >= end) {
            if (split) {
              folds.push(split);
              end = split + endStep;
              split = void 0;
            } else if (mode === FOLD_QUOTED) {
              while (prev === " " || prev === "	") {
                prev = ch;
                ch = text[i += 1];
                overflow = true;
              }
              const j = i > escEnd + 1 ? i - 2 : escStart - 1;
              if (escapedFolds[j])
                return text;
              folds.push(j);
              escapedFolds[j] = true;
              end = j + endStep;
              split = void 0;
            } else {
              overflow = true;
            }
          }
        }
        prev = ch;
      }
      if (overflow && onOverflow)
        onOverflow();
      if (folds.length === 0)
        return text;
      if (onFold)
        onFold();
      let res = text.slice(0, folds[0]);
      for (let i2 = 0; i2 < folds.length; ++i2) {
        const fold = folds[i2];
        const end2 = folds[i2 + 1] || text.length;
        if (fold === 0)
          res = `
${indent}${text.slice(0, end2)}`;
        else {
          if (mode === FOLD_QUOTED && escapedFolds[fold])
            res += `${text[fold]}\\`;
          res += `
${indent}${text.slice(fold + 1, end2)}`;
        }
      }
      return res;
    }
    function consumeMoreIndentedLines(text, i, indent) {
      let end = i;
      let start = i + 1;
      let ch = text[start];
      while (ch === " " || ch === "	") {
        if (i < start + indent) {
          ch = text[++i];
        } else {
          do {
            ch = text[++i];
          } while (ch && ch !== "\n");
          end = i;
          start = i + 1;
          ch = text[start];
        }
      }
      return end;
    }
    exports2.FOLD_BLOCK = FOLD_BLOCK;
    exports2.FOLD_FLOW = FOLD_FLOW;
    exports2.FOLD_QUOTED = FOLD_QUOTED;
    exports2.foldFlowLines = foldFlowLines;
  }
});

// ../../node_modules/yaml/dist/stringify/stringifyString.js
var require_stringifyString = __commonJS({
  "../../node_modules/yaml/dist/stringify/stringifyString.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var Scalar = require_Scalar();
    var foldFlowLines = require_foldFlowLines();
    var getFoldOptions = (ctx, isBlock) => ({
      indentAtStart: isBlock ? ctx.indent.length : ctx.indentAtStart,
      lineWidth: ctx.options.lineWidth,
      minContentWidth: ctx.options.minContentWidth
    });
    var containsDocumentMarker = (str2) => /^(%|---|\.\.\.)/m.test(str2);
    function lineLengthOverLimit(str2, lineWidth, indentLength) {
      if (!lineWidth || lineWidth < 0)
        return false;
      const limit = lineWidth - indentLength;
      const strLen = str2.length;
      if (strLen <= limit)
        return false;
      for (let i = 0, start = 0; i < strLen; ++i) {
        if (str2[i] === "\n") {
          if (i - start > limit)
            return true;
          start = i + 1;
          if (strLen - start <= limit)
            return false;
        }
      }
      return true;
    }
    function doubleQuotedString(value, ctx) {
      const json = JSON.stringify(value);
      if (ctx.options.doubleQuotedAsJSON)
        return json;
      const { implicitKey } = ctx;
      const minMultiLineLength = ctx.options.doubleQuotedMinMultiLineLength;
      const indent = ctx.indent || (containsDocumentMarker(value) ? "  " : "");
      let str2 = "";
      let start = 0;
      for (let i = 0, ch = json[i]; ch; ch = json[++i]) {
        if (ch === " " && json[i + 1] === "\\" && json[i + 2] === "n") {
          str2 += json.slice(start, i) + "\\ ";
          i += 1;
          start = i;
          ch = "\\";
        }
        if (ch === "\\")
          switch (json[i + 1]) {
            case "u":
              {
                str2 += json.slice(start, i);
                const code = json.substr(i + 2, 4);
                switch (code) {
                  case "0000":
                    str2 += "\\0";
                    break;
                  case "0007":
                    str2 += "\\a";
                    break;
                  case "000b":
                    str2 += "\\v";
                    break;
                  case "001b":
                    str2 += "\\e";
                    break;
                  case "0085":
                    str2 += "\\N";
                    break;
                  case "00a0":
                    str2 += "\\_";
                    break;
                  case "2028":
                    str2 += "\\L";
                    break;
                  case "2029":
                    str2 += "\\P";
                    break;
                  default:
                    if (code.substr(0, 2) === "00")
                      str2 += "\\x" + code.substr(2);
                    else
                      str2 += json.substr(i, 6);
                }
                i += 5;
                start = i + 1;
              }
              break;
            case "n":
              if (implicitKey || json[i + 2] === '"' || json.length < minMultiLineLength) {
                i += 1;
              } else {
                str2 += json.slice(start, i) + "\n\n";
                while (json[i + 2] === "\\" && json[i + 3] === "n" && json[i + 4] !== '"') {
                  str2 += "\n";
                  i += 2;
                }
                str2 += indent;
                if (json[i + 2] === " ")
                  str2 += "\\";
                i += 1;
                start = i + 1;
              }
              break;
            default:
              i += 1;
          }
      }
      str2 = start ? str2 + json.slice(start) : json;
      return implicitKey ? str2 : foldFlowLines.foldFlowLines(str2, indent, foldFlowLines.FOLD_QUOTED, getFoldOptions(ctx, false));
    }
    function singleQuotedString(value, ctx) {
      if (ctx.options.singleQuote === false || ctx.implicitKey && value.includes("\n") || /[ \t]\n|\n[ \t]/.test(value))
        return doubleQuotedString(value, ctx);
      const indent = ctx.indent || (containsDocumentMarker(value) ? "  " : "");
      const res = "'" + value.replace(/'/g, "''").replace(/\n+/g, `$&
${indent}`) + "'";
      return ctx.implicitKey ? res : foldFlowLines.foldFlowLines(res, indent, foldFlowLines.FOLD_FLOW, getFoldOptions(ctx, false));
    }
    function quotedString(value, ctx) {
      const { singleQuote } = ctx.options;
      let qs;
      if (singleQuote === false)
        qs = doubleQuotedString;
      else {
        const hasDouble = value.includes('"');
        const hasSingle = value.includes("'");
        if (hasDouble && !hasSingle)
          qs = singleQuotedString;
        else if (hasSingle && !hasDouble)
          qs = doubleQuotedString;
        else
          qs = singleQuote ? singleQuotedString : doubleQuotedString;
      }
      return qs(value, ctx);
    }
    var blockEndNewlines;
    try {
      blockEndNewlines = new RegExp("(^|(?<!\n))\n+(?!\n|$)", "g");
    } catch {
      blockEndNewlines = /\n+(?!\n|$)/g;
    }
    function blockString({ comment, type, value }, ctx, onComment, onChompKeep) {
      const { blockQuote, commentString, lineWidth } = ctx.options;
      if (!blockQuote || /\n[\t ]+$/.test(value)) {
        return quotedString(value, ctx);
      }
      const indent = ctx.indent || (ctx.forceBlockIndent || containsDocumentMarker(value) ? "  " : "");
      const literal = blockQuote === "literal" ? true : blockQuote === "folded" || type === Scalar.Scalar.BLOCK_FOLDED ? false : type === Scalar.Scalar.BLOCK_LITERAL ? true : !lineLengthOverLimit(value, lineWidth, indent.length);
      if (!value)
        return literal ? "|\n" : ">\n";
      let chomp;
      let endStart;
      for (endStart = value.length; endStart > 0; --endStart) {
        const ch = value[endStart - 1];
        if (ch !== "\n" && ch !== "	" && ch !== " ")
          break;
      }
      let end = value.substring(endStart);
      const endNlPos = end.indexOf("\n");
      if (endNlPos === -1) {
        chomp = "-";
      } else if (value === end || endNlPos !== end.length - 1) {
        chomp = "+";
        if (onChompKeep)
          onChompKeep();
      } else {
        chomp = "";
      }
      if (end) {
        value = value.slice(0, -end.length);
        if (end[end.length - 1] === "\n")
          end = end.slice(0, -1);
        end = end.replace(blockEndNewlines, `$&${indent}`);
      }
      let startWithSpace = false;
      let startEnd;
      let startNlPos = -1;
      for (startEnd = 0; startEnd < value.length; ++startEnd) {
        const ch = value[startEnd];
        if (ch === " ")
          startWithSpace = true;
        else if (ch === "\n")
          startNlPos = startEnd;
        else
          break;
      }
      let start = value.substring(0, startNlPos < startEnd ? startNlPos + 1 : startEnd);
      if (start) {
        value = value.substring(start.length);
        start = start.replace(/\n+/g, `$&${indent}`);
      }
      const indentSize = indent ? "2" : "1";
      let header = (startWithSpace ? indentSize : "") + chomp;
      if (comment) {
        header += " " + commentString(comment.replace(/ ?[\r\n]+/g, " "));
        if (onComment)
          onComment();
      }
      if (!literal) {
        const foldedValue = value.replace(/\n+/g, "\n$&").replace(/(?:^|\n)([\t ].*)(?:([\n\t ]*)\n(?![\n\t ]))?/g, "$1$2").replace(/\n+/g, `$&${indent}`);
        let literalFallback = false;
        const foldOptions = getFoldOptions(ctx, true);
        if (blockQuote !== "folded" && type !== Scalar.Scalar.BLOCK_FOLDED) {
          foldOptions.onOverflow = () => {
            literalFallback = true;
          };
        }
        const body = foldFlowLines.foldFlowLines(`${start}${foldedValue}${end}`, indent, foldFlowLines.FOLD_BLOCK, foldOptions);
        if (!literalFallback)
          return `>${header}
${indent}${body}`;
      }
      value = value.replace(/\n+/g, `$&${indent}`);
      return `|${header}
${indent}${start}${value}${end}`;
    }
    function plainString(item, ctx, onComment, onChompKeep) {
      const { type, value } = item;
      const { actualString, implicitKey, indent, indentStep, inFlow } = ctx;
      if (implicitKey && value.includes("\n") || inFlow && /[[\]{},]/.test(value)) {
        return quotedString(value, ctx);
      }
      if (/^[\n\t ,[\]{}#&*!|>'"%@`]|^[?-]$|^[?-][ \t]|[\n:][ \t]|[ \t]\n|[\n\t ]#|[\n\t :]$/.test(value)) {
        return implicitKey || inFlow || !value.includes("\n") ? quotedString(value, ctx) : blockString(item, ctx, onComment, onChompKeep);
      }
      if (!implicitKey && !inFlow && type !== Scalar.Scalar.PLAIN && value.includes("\n")) {
        return blockString(item, ctx, onComment, onChompKeep);
      }
      if (containsDocumentMarker(value)) {
        if (indent === "") {
          ctx.forceBlockIndent = true;
          return blockString(item, ctx, onComment, onChompKeep);
        } else if (implicitKey && indent === indentStep) {
          return quotedString(value, ctx);
        }
      }
      const str2 = value.replace(/\n+/g, `$&
${indent}`);
      if (actualString) {
        const test = (tag) => tag.default && tag.tag !== "tag:yaml.org,2002:str" && tag.test?.test(str2);
        const { compat, tags } = ctx.doc.schema;
        if (tags.some(test) || compat?.some(test))
          return quotedString(value, ctx);
      }
      return implicitKey ? str2 : foldFlowLines.foldFlowLines(str2, indent, foldFlowLines.FOLD_FLOW, getFoldOptions(ctx, false));
    }
    function stringifyString(item, ctx, onComment, onChompKeep) {
      const { implicitKey, inFlow } = ctx;
      const ss = typeof item.value === "string" ? item : Object.assign({}, item, { value: String(item.value) });
      let { type } = item;
      if (type !== Scalar.Scalar.QUOTE_DOUBLE) {
        if (/[\x00-\x08\x0b-\x1f\x7f-\x9f\u{D800}-\u{DFFF}]/u.test(ss.value))
          type = Scalar.Scalar.QUOTE_DOUBLE;
      }
      const _stringify = (_type) => {
        switch (_type) {
          case Scalar.Scalar.BLOCK_FOLDED:
          case Scalar.Scalar.BLOCK_LITERAL:
            return implicitKey || inFlow ? quotedString(ss.value, ctx) : blockString(ss, ctx, onComment, onChompKeep);
          case Scalar.Scalar.QUOTE_DOUBLE:
            return doubleQuotedString(ss.value, ctx);
          case Scalar.Scalar.QUOTE_SINGLE:
            return singleQuotedString(ss.value, ctx);
          case Scalar.Scalar.PLAIN:
            return plainString(ss, ctx, onComment, onChompKeep);
          default:
            return null;
        }
      };
      let res = _stringify(type);
      if (res === null) {
        const { defaultKeyType, defaultStringType } = ctx.options;
        const t = implicitKey && defaultKeyType || defaultStringType;
        res = _stringify(t);
        if (res === null)
          throw new Error(`Unsupported default string type ${t}`);
      }
      return res;
    }
    exports2.stringifyString = stringifyString;
  }
});

// ../../node_modules/yaml/dist/stringify/stringify.js
var require_stringify = __commonJS({
  "../../node_modules/yaml/dist/stringify/stringify.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var anchors = require_anchors();
    var identity = require_identity();
    var stringifyComment = require_stringifyComment();
    var stringifyString = require_stringifyString();
    function createStringifyContext(doc, options) {
      const opt = Object.assign({
        blockQuote: true,
        commentString: stringifyComment.stringifyComment,
        defaultKeyType: null,
        defaultStringType: "PLAIN",
        directives: null,
        doubleQuotedAsJSON: false,
        doubleQuotedMinMultiLineLength: 40,
        falseStr: "false",
        flowCollectionPadding: true,
        indentSeq: true,
        lineWidth: 80,
        minContentWidth: 20,
        nullStr: "null",
        simpleKeys: false,
        singleQuote: null,
        trailingComma: false,
        trueStr: "true",
        verifyAliasOrder: true
      }, doc.schema.toStringOptions, options);
      let inFlow;
      switch (opt.collectionStyle) {
        case "block":
          inFlow = false;
          break;
        case "flow":
          inFlow = true;
          break;
        default:
          inFlow = null;
      }
      return {
        anchors: /* @__PURE__ */ new Set(),
        doc,
        flowCollectionPadding: opt.flowCollectionPadding ? " " : "",
        indent: "",
        indentStep: typeof opt.indent === "number" ? " ".repeat(opt.indent) : "  ",
        inFlow,
        options: opt
      };
    }
    function getTagObject(tags, item) {
      if (item.tag) {
        const match = tags.filter((t) => t.tag === item.tag);
        if (match.length > 0)
          return match.find((t) => t.format === item.format) ?? match[0];
      }
      let tagObj = void 0;
      let obj;
      if (identity.isScalar(item)) {
        obj = item.value;
        let match = tags.filter((t) => t.identify?.(obj));
        if (match.length > 1) {
          const testMatch = match.filter((t) => t.test);
          if (testMatch.length > 0)
            match = testMatch;
        }
        tagObj = match.find((t) => t.format === item.format) ?? match.find((t) => !t.format);
      } else {
        obj = item;
        tagObj = tags.find((t) => t.nodeClass && obj instanceof t.nodeClass);
      }
      if (!tagObj) {
        const name = obj?.constructor?.name ?? (obj === null ? "null" : typeof obj);
        throw new Error(`Tag not resolved for ${name} value`);
      }
      return tagObj;
    }
    function stringifyProps(node, tagObj, { anchors: anchors$1, doc }) {
      if (!doc.directives)
        return "";
      const props = [];
      const anchor = (identity.isScalar(node) || identity.isCollection(node)) && node.anchor;
      if (anchor && anchors.anchorIsValid(anchor)) {
        anchors$1.add(anchor);
        props.push(`&${anchor}`);
      }
      const tag = node.tag ?? (tagObj.default ? null : tagObj.tag);
      if (tag)
        props.push(doc.directives.tagString(tag));
      return props.join(" ");
    }
    function stringify(item, ctx, onComment, onChompKeep) {
      if (identity.isPair(item))
        return item.toString(ctx, onComment, onChompKeep);
      if (identity.isAlias(item)) {
        if (ctx.doc.directives)
          return item.toString(ctx);
        if (ctx.resolvedAliases?.has(item)) {
          throw new TypeError(`Cannot stringify circular structure without alias nodes`);
        } else {
          if (ctx.resolvedAliases)
            ctx.resolvedAliases.add(item);
          else
            ctx.resolvedAliases = /* @__PURE__ */ new Set([item]);
          item = item.resolve(ctx.doc);
        }
      }
      let tagObj = void 0;
      const node = identity.isNode(item) ? item : ctx.doc.createNode(item, { onTagObj: (o) => tagObj = o });
      tagObj ?? (tagObj = getTagObject(ctx.doc.schema.tags, node));
      const props = stringifyProps(node, tagObj, ctx);
      if (props.length > 0)
        ctx.indentAtStart = (ctx.indentAtStart ?? 0) + props.length + 1;
      const str2 = typeof tagObj.stringify === "function" ? tagObj.stringify(node, ctx, onComment, onChompKeep) : identity.isScalar(node) ? stringifyString.stringifyString(node, ctx, onComment, onChompKeep) : node.toString(ctx, onComment, onChompKeep);
      if (!props)
        return str2;
      return identity.isScalar(node) || str2[0] === "{" || str2[0] === "[" ? `${props} ${str2}` : `${props}
${ctx.indent}${str2}`;
    }
    exports2.createStringifyContext = createStringifyContext;
    exports2.stringify = stringify;
  }
});

// ../../node_modules/yaml/dist/stringify/stringifyPair.js
var require_stringifyPair = __commonJS({
  "../../node_modules/yaml/dist/stringify/stringifyPair.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var Scalar = require_Scalar();
    var stringify = require_stringify();
    var stringifyComment = require_stringifyComment();
    function stringifyPair({ key, value }, ctx, onComment, onChompKeep) {
      const { allNullValues, doc, indent, indentStep, options: { commentString, indentSeq, simpleKeys } } = ctx;
      let keyComment = identity.isNode(key) && key.comment || null;
      if (simpleKeys) {
        if (keyComment) {
          throw new Error("With simple keys, key nodes cannot have comments");
        }
        if (identity.isCollection(key) || !identity.isNode(key) && typeof key === "object") {
          const msg = "With simple keys, collection cannot be used as a key value";
          throw new Error(msg);
        }
      }
      let explicitKey = !simpleKeys && (!key || keyComment && value == null && !ctx.inFlow || identity.isCollection(key) || (identity.isScalar(key) ? key.type === Scalar.Scalar.BLOCK_FOLDED || key.type === Scalar.Scalar.BLOCK_LITERAL : typeof key === "object"));
      ctx = Object.assign({}, ctx, {
        allNullValues: false,
        implicitKey: !explicitKey && (simpleKeys || !allNullValues),
        indent: indent + indentStep
      });
      let keyCommentDone = false;
      let chompKeep = false;
      let str2 = stringify.stringify(key, ctx, () => keyCommentDone = true, () => chompKeep = true);
      if (!explicitKey && !ctx.inFlow && str2.length > 1024) {
        if (simpleKeys)
          throw new Error("With simple keys, single line scalar must not span more than 1024 characters");
        explicitKey = true;
      }
      if (ctx.inFlow) {
        if (allNullValues || value == null) {
          if (keyCommentDone && onComment)
            onComment();
          return str2 === "" ? "?" : explicitKey ? `? ${str2}` : str2;
        }
      } else if (allNullValues && !simpleKeys || value == null && explicitKey) {
        str2 = `? ${str2}`;
        if (keyComment && !keyCommentDone) {
          str2 += stringifyComment.lineComment(str2, ctx.indent, commentString(keyComment));
        } else if (chompKeep && onChompKeep)
          onChompKeep();
        return str2;
      }
      if (keyCommentDone)
        keyComment = null;
      if (explicitKey) {
        if (keyComment)
          str2 += stringifyComment.lineComment(str2, ctx.indent, commentString(keyComment));
        str2 = `? ${str2}
${indent}:`;
      } else {
        str2 = `${str2}:`;
        if (keyComment)
          str2 += stringifyComment.lineComment(str2, ctx.indent, commentString(keyComment));
      }
      let vsb, vcb, valueComment;
      if (identity.isNode(value)) {
        vsb = !!value.spaceBefore;
        vcb = value.commentBefore;
        valueComment = value.comment;
      } else {
        vsb = false;
        vcb = null;
        valueComment = null;
        if (value && typeof value === "object")
          value = doc.createNode(value);
      }
      ctx.implicitKey = false;
      if (!explicitKey && !keyComment && identity.isScalar(value))
        ctx.indentAtStart = str2.length + 1;
      chompKeep = false;
      if (!indentSeq && indentStep.length >= 2 && !ctx.inFlow && !explicitKey && identity.isSeq(value) && !value.flow && !value.tag && !value.anchor) {
        ctx.indent = ctx.indent.substring(2);
      }
      let valueCommentDone = false;
      const valueStr = stringify.stringify(value, ctx, () => valueCommentDone = true, () => chompKeep = true);
      let ws = " ";
      if (keyComment || vsb || vcb) {
        ws = vsb ? "\n" : "";
        if (vcb) {
          const cs = commentString(vcb);
          ws += `
${stringifyComment.indentComment(cs, ctx.indent)}`;
        }
        if (valueStr === "" && !ctx.inFlow) {
          if (ws === "\n" && valueComment)
            ws = "\n\n";
        } else {
          ws += `
${ctx.indent}`;
        }
      } else if (!explicitKey && identity.isCollection(value)) {
        const vs0 = valueStr[0];
        const nl0 = valueStr.indexOf("\n");
        const hasNewline = nl0 !== -1;
        const flow = ctx.inFlow ?? value.flow ?? value.items.length === 0;
        if (hasNewline || !flow) {
          let hasPropsLine = false;
          if (hasNewline && (vs0 === "&" || vs0 === "!")) {
            let sp0 = valueStr.indexOf(" ");
            if (vs0 === "&" && sp0 !== -1 && sp0 < nl0 && valueStr[sp0 + 1] === "!") {
              sp0 = valueStr.indexOf(" ", sp0 + 1);
            }
            if (sp0 === -1 || nl0 < sp0)
              hasPropsLine = true;
          }
          if (!hasPropsLine)
            ws = `
${ctx.indent}`;
        }
      } else if (valueStr === "" || valueStr[0] === "\n") {
        ws = "";
      }
      str2 += ws + valueStr;
      if (ctx.inFlow) {
        if (valueCommentDone && onComment)
          onComment();
      } else if (valueComment && !valueCommentDone) {
        str2 += stringifyComment.lineComment(str2, ctx.indent, commentString(valueComment));
      } else if (chompKeep && onChompKeep) {
        onChompKeep();
      }
      return str2;
    }
    exports2.stringifyPair = stringifyPair;
  }
});

// ../../node_modules/yaml/dist/log.js
var require_log = __commonJS({
  "../../node_modules/yaml/dist/log.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var node_process = require("process");
    function debug(logLevel, ...messages) {
      if (logLevel === "debug")
        console.log(...messages);
    }
    function warn(logLevel, warning) {
      if (logLevel === "debug" || logLevel === "warn") {
        if (typeof node_process.emitWarning === "function")
          node_process.emitWarning(warning);
        else
          console.warn(warning);
      }
    }
    exports2.debug = debug;
    exports2.warn = warn;
  }
});

// ../../node_modules/yaml/dist/schema/yaml-1.1/merge.js
var require_merge = __commonJS({
  "../../node_modules/yaml/dist/schema/yaml-1.1/merge.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var Scalar = require_Scalar();
    var MERGE_KEY = "<<";
    var merge = {
      identify: (value) => value === MERGE_KEY || typeof value === "symbol" && value.description === MERGE_KEY,
      default: "key",
      tag: "tag:yaml.org,2002:merge",
      test: /^<<$/,
      resolve: () => Object.assign(new Scalar.Scalar(Symbol(MERGE_KEY)), {
        addToJSMap: addMergeToJSMap
      }),
      stringify: () => MERGE_KEY
    };
    var isMergeKey = (ctx, key) => (merge.identify(key) || identity.isScalar(key) && (!key.type || key.type === Scalar.Scalar.PLAIN) && merge.identify(key.value)) && ctx?.doc.schema.tags.some((tag) => tag.tag === merge.tag && tag.default);
    function addMergeToJSMap(ctx, map, value) {
      const source = resolveAliasValue(ctx, value);
      if (identity.isSeq(source))
        for (const it of source.items)
          mergeValue(ctx, map, it);
      else if (Array.isArray(source))
        for (const it of source)
          mergeValue(ctx, map, it);
      else
        mergeValue(ctx, map, source);
    }
    function mergeValue(ctx, map, value) {
      const source = resolveAliasValue(ctx, value);
      if (!identity.isMap(source))
        throw new Error("Merge sources must be maps or map aliases");
      const srcMap = source.toJSON(null, ctx, Map);
      for (const [key, value2] of srcMap) {
        if (map instanceof Map) {
          if (!map.has(key))
            map.set(key, value2);
        } else if (map instanceof Set) {
          map.add(key);
        } else if (!Object.prototype.hasOwnProperty.call(map, key)) {
          Object.defineProperty(map, key, {
            value: value2,
            writable: true,
            enumerable: true,
            configurable: true
          });
        }
      }
      return map;
    }
    function resolveAliasValue(ctx, value) {
      return ctx && identity.isAlias(value) ? value.resolve(ctx.doc, ctx) : value;
    }
    exports2.addMergeToJSMap = addMergeToJSMap;
    exports2.isMergeKey = isMergeKey;
    exports2.merge = merge;
  }
});

// ../../node_modules/yaml/dist/nodes/addPairToJSMap.js
var require_addPairToJSMap = __commonJS({
  "../../node_modules/yaml/dist/nodes/addPairToJSMap.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var log = require_log();
    var merge = require_merge();
    var stringify = require_stringify();
    var identity = require_identity();
    var toJS = require_toJS();
    function addPairToJSMap(ctx, map, { key, value }) {
      if (identity.isNode(key) && key.addToJSMap)
        key.addToJSMap(ctx, map, value);
      else if (merge.isMergeKey(ctx, key))
        merge.addMergeToJSMap(ctx, map, value);
      else {
        const jsKey = toJS.toJS(key, "", ctx);
        if (map instanceof Map) {
          map.set(jsKey, toJS.toJS(value, jsKey, ctx));
        } else if (map instanceof Set) {
          map.add(jsKey);
        } else {
          const stringKey = stringifyKey(key, jsKey, ctx);
          const jsValue = toJS.toJS(value, stringKey, ctx);
          if (stringKey in map)
            Object.defineProperty(map, stringKey, {
              value: jsValue,
              writable: true,
              enumerable: true,
              configurable: true
            });
          else
            map[stringKey] = jsValue;
        }
      }
      return map;
    }
    function stringifyKey(key, jsKey, ctx) {
      if (jsKey === null)
        return "";
      if (typeof jsKey !== "object")
        return String(jsKey);
      if (identity.isNode(key) && ctx?.doc) {
        const strCtx = stringify.createStringifyContext(ctx.doc, {});
        strCtx.anchors = /* @__PURE__ */ new Set();
        for (const node of ctx.anchors.keys())
          strCtx.anchors.add(node.anchor);
        strCtx.inFlow = true;
        strCtx.inStringifyKey = true;
        const strKey = key.toString(strCtx);
        if (!ctx.mapKeyWarned) {
          let jsonStr = JSON.stringify(strKey);
          if (jsonStr.length > 40)
            jsonStr = jsonStr.substring(0, 36) + '..."';
          log.warn(ctx.doc.options.logLevel, `Keys with collection values will be stringified due to JS Object restrictions: ${jsonStr}. Set mapAsMap: true to use object keys.`);
          ctx.mapKeyWarned = true;
        }
        return strKey;
      }
      return JSON.stringify(jsKey);
    }
    exports2.addPairToJSMap = addPairToJSMap;
  }
});

// ../../node_modules/yaml/dist/nodes/Pair.js
var require_Pair = __commonJS({
  "../../node_modules/yaml/dist/nodes/Pair.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var createNode = require_createNode();
    var stringifyPair = require_stringifyPair();
    var addPairToJSMap = require_addPairToJSMap();
    var identity = require_identity();
    function createPair(key, value, ctx) {
      const k = createNode.createNode(key, void 0, ctx);
      const v = createNode.createNode(value, void 0, ctx);
      return new Pair(k, v);
    }
    var Pair = class _Pair {
      constructor(key, value = null) {
        Object.defineProperty(this, identity.NODE_TYPE, { value: identity.PAIR });
        this.key = key;
        this.value = value;
      }
      clone(schema) {
        let { key, value } = this;
        if (identity.isNode(key))
          key = key.clone(schema);
        if (identity.isNode(value))
          value = value.clone(schema);
        return new _Pair(key, value);
      }
      toJSON(_, ctx) {
        const pair = ctx?.mapAsMap ? /* @__PURE__ */ new Map() : {};
        return addPairToJSMap.addPairToJSMap(ctx, pair, this);
      }
      toString(ctx, onComment, onChompKeep) {
        return ctx?.doc ? stringifyPair.stringifyPair(this, ctx, onComment, onChompKeep) : JSON.stringify(this);
      }
    };
    exports2.Pair = Pair;
    exports2.createPair = createPair;
  }
});

// ../../node_modules/yaml/dist/stringify/stringifyCollection.js
var require_stringifyCollection = __commonJS({
  "../../node_modules/yaml/dist/stringify/stringifyCollection.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var stringify = require_stringify();
    var stringifyComment = require_stringifyComment();
    function stringifyCollection(collection, ctx, options) {
      const flow = ctx.inFlow ?? collection.flow;
      const stringify2 = flow ? stringifyFlowCollection : stringifyBlockCollection;
      return stringify2(collection, ctx, options);
    }
    function stringifyBlockCollection({ comment, items }, ctx, { blockItemPrefix, flowChars, itemIndent, onChompKeep, onComment }) {
      const { indent, options: { commentString } } = ctx;
      const itemCtx = Object.assign({}, ctx, { indent: itemIndent, type: null });
      let chompKeep = false;
      const lines = [];
      for (let i = 0; i < items.length; ++i) {
        const item = items[i];
        let comment2 = null;
        if (identity.isNode(item)) {
          if (!chompKeep && item.spaceBefore)
            lines.push("");
          addCommentBefore(ctx, lines, item.commentBefore, chompKeep);
          if (item.comment)
            comment2 = item.comment;
        } else if (identity.isPair(item)) {
          const ik = identity.isNode(item.key) ? item.key : null;
          if (ik) {
            if (!chompKeep && ik.spaceBefore)
              lines.push("");
            addCommentBefore(ctx, lines, ik.commentBefore, chompKeep);
          }
        }
        chompKeep = false;
        let str3 = stringify.stringify(item, itemCtx, () => comment2 = null, () => chompKeep = true);
        if (comment2)
          str3 += stringifyComment.lineComment(str3, itemIndent, commentString(comment2));
        if (chompKeep && comment2)
          chompKeep = false;
        lines.push(blockItemPrefix + str3);
      }
      let str2;
      if (lines.length === 0) {
        str2 = flowChars.start + flowChars.end;
      } else {
        str2 = lines[0];
        for (let i = 1; i < lines.length; ++i) {
          const line = lines[i];
          str2 += line ? `
${indent}${line}` : "\n";
        }
      }
      if (comment) {
        str2 += "\n" + stringifyComment.indentComment(commentString(comment), indent);
        if (onComment)
          onComment();
      } else if (chompKeep && onChompKeep)
        onChompKeep();
      return str2;
    }
    function stringifyFlowCollection({ items }, ctx, { flowChars, itemIndent }) {
      const { indent, indentStep, flowCollectionPadding: fcPadding, options: { commentString } } = ctx;
      itemIndent += indentStep;
      const itemCtx = Object.assign({}, ctx, {
        indent: itemIndent,
        inFlow: true,
        type: null
      });
      let reqNewline = false;
      let linesAtValue = 0;
      const lines = [];
      for (let i = 0; i < items.length; ++i) {
        const item = items[i];
        let comment = null;
        if (identity.isNode(item)) {
          if (item.spaceBefore)
            lines.push("");
          addCommentBefore(ctx, lines, item.commentBefore, false);
          if (item.comment)
            comment = item.comment;
        } else if (identity.isPair(item)) {
          const ik = identity.isNode(item.key) ? item.key : null;
          if (ik) {
            if (ik.spaceBefore)
              lines.push("");
            addCommentBefore(ctx, lines, ik.commentBefore, false);
            if (ik.comment)
              reqNewline = true;
          }
          const iv = identity.isNode(item.value) ? item.value : null;
          if (iv) {
            if (iv.comment)
              comment = iv.comment;
            if (iv.commentBefore)
              reqNewline = true;
          } else if (item.value == null && ik?.comment) {
            comment = ik.comment;
          }
        }
        if (comment)
          reqNewline = true;
        let str2 = stringify.stringify(item, itemCtx, () => comment = null);
        reqNewline || (reqNewline = lines.length > linesAtValue || str2.includes("\n"));
        if (i < items.length - 1) {
          str2 += ",";
        } else if (ctx.options.trailingComma) {
          if (ctx.options.lineWidth > 0) {
            reqNewline || (reqNewline = lines.reduce((sum, line) => sum + line.length + 2, 2) + (str2.length + 2) > ctx.options.lineWidth);
          }
          if (reqNewline) {
            str2 += ",";
          }
        }
        if (comment)
          str2 += stringifyComment.lineComment(str2, itemIndent, commentString(comment));
        lines.push(str2);
        linesAtValue = lines.length;
      }
      const { start, end } = flowChars;
      if (lines.length === 0) {
        return start + end;
      } else {
        if (!reqNewline) {
          const len = lines.reduce((sum, line) => sum + line.length + 2, 2);
          reqNewline = ctx.options.lineWidth > 0 && len > ctx.options.lineWidth;
        }
        if (reqNewline) {
          let str2 = start;
          for (const line of lines)
            str2 += line ? `
${indentStep}${indent}${line}` : "\n";
          return `${str2}
${indent}${end}`;
        } else {
          return `${start}${fcPadding}${lines.join(" ")}${fcPadding}${end}`;
        }
      }
    }
    function addCommentBefore({ indent, options: { commentString } }, lines, comment, chompKeep) {
      if (comment && chompKeep)
        comment = comment.replace(/^\n+/, "");
      if (comment) {
        const ic = stringifyComment.indentComment(commentString(comment), indent);
        lines.push(ic.trimStart());
      }
    }
    exports2.stringifyCollection = stringifyCollection;
  }
});

// ../../node_modules/yaml/dist/nodes/YAMLMap.js
var require_YAMLMap = __commonJS({
  "../../node_modules/yaml/dist/nodes/YAMLMap.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var stringifyCollection = require_stringifyCollection();
    var addPairToJSMap = require_addPairToJSMap();
    var Collection = require_Collection();
    var identity = require_identity();
    var Pair = require_Pair();
    var Scalar = require_Scalar();
    function findPair(items, key) {
      const k = identity.isScalar(key) ? key.value : key;
      for (const it of items) {
        if (identity.isPair(it)) {
          if (it.key === key || it.key === k)
            return it;
          if (identity.isScalar(it.key) && it.key.value === k)
            return it;
        }
      }
      return void 0;
    }
    var YAMLMap = class extends Collection.Collection {
      static get tagName() {
        return "tag:yaml.org,2002:map";
      }
      constructor(schema) {
        super(identity.MAP, schema);
        this.items = [];
      }
      /**
       * A generic collection parsing method that can be extended
       * to other node classes that inherit from YAMLMap
       */
      static from(schema, obj, ctx) {
        const { keepUndefined, replacer } = ctx;
        const map = new this(schema);
        const add = (key, value) => {
          if (typeof replacer === "function")
            value = replacer.call(obj, key, value);
          else if (Array.isArray(replacer) && !replacer.includes(key))
            return;
          if (value !== void 0 || keepUndefined)
            map.items.push(Pair.createPair(key, value, ctx));
        };
        if (obj instanceof Map) {
          for (const [key, value] of obj)
            add(key, value);
        } else if (obj && typeof obj === "object") {
          for (const key of Object.keys(obj))
            add(key, obj[key]);
        }
        if (typeof schema.sortMapEntries === "function") {
          map.items.sort(schema.sortMapEntries);
        }
        return map;
      }
      /**
       * Adds a value to the collection.
       *
       * @param overwrite - If not set `true`, using a key that is already in the
       *   collection will throw. Otherwise, overwrites the previous value.
       */
      add(pair, overwrite) {
        let _pair;
        if (identity.isPair(pair))
          _pair = pair;
        else if (!pair || typeof pair !== "object" || !("key" in pair)) {
          _pair = new Pair.Pair(pair, pair?.value);
        } else
          _pair = new Pair.Pair(pair.key, pair.value);
        const prev = findPair(this.items, _pair.key);
        const sortEntries = this.schema?.sortMapEntries;
        if (prev) {
          if (!overwrite)
            throw new Error(`Key ${_pair.key} already set`);
          if (identity.isScalar(prev.value) && Scalar.isScalarValue(_pair.value))
            prev.value.value = _pair.value;
          else
            prev.value = _pair.value;
        } else if (sortEntries) {
          const i = this.items.findIndex((item) => sortEntries(_pair, item) < 0);
          if (i === -1)
            this.items.push(_pair);
          else
            this.items.splice(i, 0, _pair);
        } else {
          this.items.push(_pair);
        }
      }
      delete(key) {
        const it = findPair(this.items, key);
        if (!it)
          return false;
        const del = this.items.splice(this.items.indexOf(it), 1);
        return del.length > 0;
      }
      get(key, keepScalar) {
        const it = findPair(this.items, key);
        const node = it?.value;
        return (!keepScalar && identity.isScalar(node) ? node.value : node) ?? void 0;
      }
      has(key) {
        return !!findPair(this.items, key);
      }
      set(key, value) {
        this.add(new Pair.Pair(key, value), true);
      }
      /**
       * @param ctx - Conversion context, originally set in Document#toJS()
       * @param {Class} Type - If set, forces the returned collection type
       * @returns Instance of Type, Map, or Object
       */
      toJSON(_, ctx, Type) {
        const map = Type ? new Type() : ctx?.mapAsMap ? /* @__PURE__ */ new Map() : {};
        if (ctx?.onCreate)
          ctx.onCreate(map);
        for (const item of this.items)
          addPairToJSMap.addPairToJSMap(ctx, map, item);
        return map;
      }
      toString(ctx, onComment, onChompKeep) {
        if (!ctx)
          return JSON.stringify(this);
        for (const item of this.items) {
          if (!identity.isPair(item))
            throw new Error(`Map items must all be pairs; found ${JSON.stringify(item)} instead`);
        }
        if (!ctx.allNullValues && this.hasAllNullValues(false))
          ctx = Object.assign({}, ctx, { allNullValues: true });
        return stringifyCollection.stringifyCollection(this, ctx, {
          blockItemPrefix: "",
          flowChars: { start: "{", end: "}" },
          itemIndent: ctx.indent || "",
          onChompKeep,
          onComment
        });
      }
    };
    exports2.YAMLMap = YAMLMap;
    exports2.findPair = findPair;
  }
});

// ../../node_modules/yaml/dist/schema/common/map.js
var require_map = __commonJS({
  "../../node_modules/yaml/dist/schema/common/map.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var YAMLMap = require_YAMLMap();
    var map = {
      collection: "map",
      default: true,
      nodeClass: YAMLMap.YAMLMap,
      tag: "tag:yaml.org,2002:map",
      resolve(map2, onError2) {
        if (!identity.isMap(map2))
          onError2("Expected a mapping for this tag");
        return map2;
      },
      createNode: (schema, obj, ctx) => YAMLMap.YAMLMap.from(schema, obj, ctx)
    };
    exports2.map = map;
  }
});

// ../../node_modules/yaml/dist/nodes/YAMLSeq.js
var require_YAMLSeq = __commonJS({
  "../../node_modules/yaml/dist/nodes/YAMLSeq.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var createNode = require_createNode();
    var stringifyCollection = require_stringifyCollection();
    var Collection = require_Collection();
    var identity = require_identity();
    var Scalar = require_Scalar();
    var toJS = require_toJS();
    var YAMLSeq = class extends Collection.Collection {
      static get tagName() {
        return "tag:yaml.org,2002:seq";
      }
      constructor(schema) {
        super(identity.SEQ, schema);
        this.items = [];
      }
      add(value) {
        this.items.push(value);
      }
      /**
       * Removes a value from the collection.
       *
       * `key` must contain a representation of an integer for this to succeed.
       * It may be wrapped in a `Scalar`.
       *
       * @returns `true` if the item was found and removed.
       */
      delete(key) {
        const idx = asItemIndex(key);
        if (typeof idx !== "number")
          return false;
        const del = this.items.splice(idx, 1);
        return del.length > 0;
      }
      get(key, keepScalar) {
        const idx = asItemIndex(key);
        if (typeof idx !== "number")
          return void 0;
        const it = this.items[idx];
        return !keepScalar && identity.isScalar(it) ? it.value : it;
      }
      /**
       * Checks if the collection includes a value with the key `key`.
       *
       * `key` must contain a representation of an integer for this to succeed.
       * It may be wrapped in a `Scalar`.
       */
      has(key) {
        const idx = asItemIndex(key);
        return typeof idx === "number" && idx < this.items.length;
      }
      /**
       * Sets a value in this collection. For `!!set`, `value` needs to be a
       * boolean to add/remove the item from the set.
       *
       * If `key` does not contain a representation of an integer, this will throw.
       * It may be wrapped in a `Scalar`.
       */
      set(key, value) {
        const idx = asItemIndex(key);
        if (typeof idx !== "number")
          throw new Error(`Expected a valid index, not ${key}.`);
        const prev = this.items[idx];
        if (identity.isScalar(prev) && Scalar.isScalarValue(value))
          prev.value = value;
        else
          this.items[idx] = value;
      }
      toJSON(_, ctx) {
        const seq = [];
        if (ctx?.onCreate)
          ctx.onCreate(seq);
        let i = 0;
        for (const item of this.items)
          seq.push(toJS.toJS(item, String(i++), ctx));
        return seq;
      }
      toString(ctx, onComment, onChompKeep) {
        if (!ctx)
          return JSON.stringify(this);
        return stringifyCollection.stringifyCollection(this, ctx, {
          blockItemPrefix: "- ",
          flowChars: { start: "[", end: "]" },
          itemIndent: (ctx.indent || "") + "  ",
          onChompKeep,
          onComment
        });
      }
      static from(schema, obj, ctx) {
        const { replacer } = ctx;
        const seq = new this(schema);
        if (obj && Symbol.iterator in Object(obj)) {
          let i = 0;
          for (let it of obj) {
            if (typeof replacer === "function") {
              const key = obj instanceof Set ? it : String(i++);
              it = replacer.call(obj, key, it);
            }
            seq.items.push(createNode.createNode(it, void 0, ctx));
          }
        }
        return seq;
      }
    };
    function asItemIndex(key) {
      let idx = identity.isScalar(key) ? key.value : key;
      if (idx && typeof idx === "string")
        idx = Number(idx);
      return typeof idx === "number" && Number.isInteger(idx) && idx >= 0 ? idx : null;
    }
    exports2.YAMLSeq = YAMLSeq;
  }
});

// ../../node_modules/yaml/dist/schema/common/seq.js
var require_seq = __commonJS({
  "../../node_modules/yaml/dist/schema/common/seq.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var YAMLSeq = require_YAMLSeq();
    var seq = {
      collection: "seq",
      default: true,
      nodeClass: YAMLSeq.YAMLSeq,
      tag: "tag:yaml.org,2002:seq",
      resolve(seq2, onError2) {
        if (!identity.isSeq(seq2))
          onError2("Expected a sequence for this tag");
        return seq2;
      },
      createNode: (schema, obj, ctx) => YAMLSeq.YAMLSeq.from(schema, obj, ctx)
    };
    exports2.seq = seq;
  }
});

// ../../node_modules/yaml/dist/schema/common/string.js
var require_string = __commonJS({
  "../../node_modules/yaml/dist/schema/common/string.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var stringifyString = require_stringifyString();
    var string = {
      identify: (value) => typeof value === "string",
      default: true,
      tag: "tag:yaml.org,2002:str",
      resolve: (str2) => str2,
      stringify(item, ctx, onComment, onChompKeep) {
        ctx = Object.assign({ actualString: true }, ctx);
        return stringifyString.stringifyString(item, ctx, onComment, onChompKeep);
      }
    };
    exports2.string = string;
  }
});

// ../../node_modules/yaml/dist/schema/common/null.js
var require_null = __commonJS({
  "../../node_modules/yaml/dist/schema/common/null.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var Scalar = require_Scalar();
    var nullTag = {
      identify: (value) => value == null,
      createNode: () => new Scalar.Scalar(null),
      default: true,
      tag: "tag:yaml.org,2002:null",
      test: /^(?:~|[Nn]ull|NULL)?$/,
      resolve: () => new Scalar.Scalar(null),
      stringify: ({ source }, ctx) => typeof source === "string" && nullTag.test.test(source) ? source : ctx.options.nullStr
    };
    exports2.nullTag = nullTag;
  }
});

// ../../node_modules/yaml/dist/schema/core/bool.js
var require_bool = __commonJS({
  "../../node_modules/yaml/dist/schema/core/bool.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var Scalar = require_Scalar();
    var boolTag = {
      identify: (value) => typeof value === "boolean",
      default: true,
      tag: "tag:yaml.org,2002:bool",
      test: /^(?:[Tt]rue|TRUE|[Ff]alse|FALSE)$/,
      resolve: (str2) => new Scalar.Scalar(str2[0] === "t" || str2[0] === "T"),
      stringify({ source, value }, ctx) {
        if (source && boolTag.test.test(source)) {
          const sv = source[0] === "t" || source[0] === "T";
          if (value === sv)
            return source;
        }
        return value ? ctx.options.trueStr : ctx.options.falseStr;
      }
    };
    exports2.boolTag = boolTag;
  }
});

// ../../node_modules/yaml/dist/stringify/stringifyNumber.js
var require_stringifyNumber = __commonJS({
  "../../node_modules/yaml/dist/stringify/stringifyNumber.js"(exports2) {
    "use strict";
    init_cjs_shims();
    function stringifyNumber({ format, minFractionDigits, tag, value }) {
      if (typeof value === "bigint")
        return String(value);
      const num = typeof value === "number" ? value : Number(value);
      if (!isFinite(num))
        return isNaN(num) ? ".nan" : num < 0 ? "-.inf" : ".inf";
      let n = Object.is(value, -0) ? "-0" : JSON.stringify(value);
      if (!format && minFractionDigits && (!tag || tag === "tag:yaml.org,2002:float") && /^-?\d/.test(n) && !n.includes("e")) {
        let i = n.indexOf(".");
        if (i < 0) {
          i = n.length;
          n += ".";
        }
        let d = minFractionDigits - (n.length - i - 1);
        while (d-- > 0)
          n += "0";
      }
      return n;
    }
    exports2.stringifyNumber = stringifyNumber;
  }
});

// ../../node_modules/yaml/dist/schema/core/float.js
var require_float = __commonJS({
  "../../node_modules/yaml/dist/schema/core/float.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var Scalar = require_Scalar();
    var stringifyNumber = require_stringifyNumber();
    var floatNaN = {
      identify: (value) => typeof value === "number",
      default: true,
      tag: "tag:yaml.org,2002:float",
      test: /^(?:[-+]?\.(?:inf|Inf|INF)|\.nan|\.NaN|\.NAN)$/,
      resolve: (str2) => str2.slice(-3).toLowerCase() === "nan" ? NaN : str2[0] === "-" ? Number.NEGATIVE_INFINITY : Number.POSITIVE_INFINITY,
      stringify: stringifyNumber.stringifyNumber
    };
    var floatExp = {
      identify: (value) => typeof value === "number",
      default: true,
      tag: "tag:yaml.org,2002:float",
      format: "EXP",
      test: /^[-+]?(?:\.[0-9]+|[0-9]+(?:\.[0-9]*)?)[eE][-+]?[0-9]+$/,
      resolve: (str2) => parseFloat(str2),
      stringify(node) {
        const num = Number(node.value);
        return isFinite(num) ? num.toExponential() : stringifyNumber.stringifyNumber(node);
      }
    };
    var float = {
      identify: (value) => typeof value === "number",
      default: true,
      tag: "tag:yaml.org,2002:float",
      test: /^[-+]?(?:\.[0-9]+|[0-9]+\.[0-9]*)$/,
      resolve(str2) {
        const node = new Scalar.Scalar(parseFloat(str2));
        const dot = str2.indexOf(".");
        if (dot !== -1 && str2[str2.length - 1] === "0")
          node.minFractionDigits = str2.length - dot - 1;
        return node;
      },
      stringify: stringifyNumber.stringifyNumber
    };
    exports2.float = float;
    exports2.floatExp = floatExp;
    exports2.floatNaN = floatNaN;
  }
});

// ../../node_modules/yaml/dist/schema/core/int.js
var require_int = __commonJS({
  "../../node_modules/yaml/dist/schema/core/int.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var stringifyNumber = require_stringifyNumber();
    var intIdentify = (value) => typeof value === "bigint" || Number.isInteger(value);
    var intResolve = (str2, offset, radix, { intAsBigInt }) => intAsBigInt ? BigInt(str2) : parseInt(str2.substring(offset), radix);
    function intStringify(node, radix, prefix) {
      const { value } = node;
      if (intIdentify(value) && value >= 0)
        return prefix + value.toString(radix);
      return stringifyNumber.stringifyNumber(node);
    }
    var intOct = {
      identify: (value) => intIdentify(value) && value >= 0,
      default: true,
      tag: "tag:yaml.org,2002:int",
      format: "OCT",
      test: /^0o[0-7]+$/,
      resolve: (str2, _onError, opt) => intResolve(str2, 2, 8, opt),
      stringify: (node) => intStringify(node, 8, "0o")
    };
    var int = {
      identify: intIdentify,
      default: true,
      tag: "tag:yaml.org,2002:int",
      test: /^[-+]?[0-9]+$/,
      resolve: (str2, _onError, opt) => intResolve(str2, 0, 10, opt),
      stringify: stringifyNumber.stringifyNumber
    };
    var intHex = {
      identify: (value) => intIdentify(value) && value >= 0,
      default: true,
      tag: "tag:yaml.org,2002:int",
      format: "HEX",
      test: /^0x[0-9a-fA-F]+$/,
      resolve: (str2, _onError, opt) => intResolve(str2, 2, 16, opt),
      stringify: (node) => intStringify(node, 16, "0x")
    };
    exports2.int = int;
    exports2.intHex = intHex;
    exports2.intOct = intOct;
  }
});

// ../../node_modules/yaml/dist/schema/core/schema.js
var require_schema = __commonJS({
  "../../node_modules/yaml/dist/schema/core/schema.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var map = require_map();
    var _null = require_null();
    var seq = require_seq();
    var string = require_string();
    var bool = require_bool();
    var float = require_float();
    var int = require_int();
    var schema = [
      map.map,
      seq.seq,
      string.string,
      _null.nullTag,
      bool.boolTag,
      int.intOct,
      int.int,
      int.intHex,
      float.floatNaN,
      float.floatExp,
      float.float
    ];
    exports2.schema = schema;
  }
});

// ../../node_modules/yaml/dist/schema/json/schema.js
var require_schema2 = __commonJS({
  "../../node_modules/yaml/dist/schema/json/schema.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var Scalar = require_Scalar();
    var map = require_map();
    var seq = require_seq();
    function intIdentify(value) {
      return typeof value === "bigint" || Number.isInteger(value);
    }
    var stringifyJSON = ({ value }) => JSON.stringify(value);
    var jsonScalars = [
      {
        identify: (value) => typeof value === "string",
        default: true,
        tag: "tag:yaml.org,2002:str",
        resolve: (str2) => str2,
        stringify: stringifyJSON
      },
      {
        identify: (value) => value == null,
        createNode: () => new Scalar.Scalar(null),
        default: true,
        tag: "tag:yaml.org,2002:null",
        test: /^null$/,
        resolve: () => null,
        stringify: stringifyJSON
      },
      {
        identify: (value) => typeof value === "boolean",
        default: true,
        tag: "tag:yaml.org,2002:bool",
        test: /^true$|^false$/,
        resolve: (str2) => str2 === "true",
        stringify: stringifyJSON
      },
      {
        identify: intIdentify,
        default: true,
        tag: "tag:yaml.org,2002:int",
        test: /^-?(?:0|[1-9][0-9]*)$/,
        resolve: (str2, _onError, { intAsBigInt }) => intAsBigInt ? BigInt(str2) : parseInt(str2, 10),
        stringify: ({ value }) => intIdentify(value) ? value.toString() : JSON.stringify(value)
      },
      {
        identify: (value) => typeof value === "number",
        default: true,
        tag: "tag:yaml.org,2002:float",
        test: /^-?(?:0|[1-9][0-9]*)(?:\.[0-9]*)?(?:[eE][-+]?[0-9]+)?$/,
        resolve: (str2) => parseFloat(str2),
        stringify: stringifyJSON
      }
    ];
    var jsonError = {
      default: true,
      tag: "",
      test: /^/,
      resolve(str2, onError2) {
        onError2(`Unresolved plain scalar ${JSON.stringify(str2)}`);
        return str2;
      }
    };
    var schema = [map.map, seq.seq].concat(jsonScalars, jsonError);
    exports2.schema = schema;
  }
});

// ../../node_modules/yaml/dist/schema/yaml-1.1/binary.js
var require_binary = __commonJS({
  "../../node_modules/yaml/dist/schema/yaml-1.1/binary.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var node_buffer = require("buffer");
    var Scalar = require_Scalar();
    var stringifyString = require_stringifyString();
    var binary = {
      identify: (value) => value instanceof Uint8Array,
      // Buffer inherits from Uint8Array
      default: false,
      tag: "tag:yaml.org,2002:binary",
      /**
       * Returns a Buffer in node and an Uint8Array in browsers
       *
       * To use the resulting buffer as an image, you'll want to do something like:
       *
       *   const blob = new Blob([buffer], { type: 'image/jpeg' })
       *   document.querySelector('#photo').src = URL.createObjectURL(blob)
       */
      resolve(src, onError2) {
        if (typeof node_buffer.Buffer === "function") {
          return node_buffer.Buffer.from(src, "base64");
        } else if (typeof atob === "function") {
          const str2 = atob(src.replace(/[\n\r]/g, ""));
          const buffer2 = new Uint8Array(str2.length);
          for (let i = 0; i < str2.length; ++i)
            buffer2[i] = str2.charCodeAt(i);
          return buffer2;
        } else {
          onError2("This environment does not support reading binary tags; either Buffer or atob is required");
          return src;
        }
      },
      stringify({ comment, type, value }, ctx, onComment, onChompKeep) {
        if (!value)
          return "";
        const buf = value;
        let str2;
        if (typeof node_buffer.Buffer === "function") {
          str2 = buf instanceof node_buffer.Buffer ? buf.toString("base64") : node_buffer.Buffer.from(buf.buffer).toString("base64");
        } else if (typeof btoa === "function") {
          let s = "";
          for (let i = 0; i < buf.length; ++i)
            s += String.fromCharCode(buf[i]);
          str2 = btoa(s);
        } else {
          throw new Error("This environment does not support writing binary tags; either Buffer or btoa is required");
        }
        type ?? (type = Scalar.Scalar.BLOCK_LITERAL);
        if (type !== Scalar.Scalar.QUOTE_DOUBLE) {
          const lineWidth = Math.max(ctx.options.lineWidth - ctx.indent.length, ctx.options.minContentWidth);
          const n = Math.ceil(str2.length / lineWidth);
          const lines = new Array(n);
          for (let i = 0, o = 0; i < n; ++i, o += lineWidth) {
            lines[i] = str2.substr(o, lineWidth);
          }
          str2 = lines.join(type === Scalar.Scalar.BLOCK_LITERAL ? "\n" : " ");
        }
        return stringifyString.stringifyString({ comment, type, value: str2 }, ctx, onComment, onChompKeep);
      }
    };
    exports2.binary = binary;
  }
});

// ../../node_modules/yaml/dist/schema/yaml-1.1/pairs.js
var require_pairs = __commonJS({
  "../../node_modules/yaml/dist/schema/yaml-1.1/pairs.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var Pair = require_Pair();
    var Scalar = require_Scalar();
    var YAMLSeq = require_YAMLSeq();
    function resolvePairs(seq, onError2) {
      if (identity.isSeq(seq)) {
        for (let i = 0; i < seq.items.length; ++i) {
          let item = seq.items[i];
          if (identity.isPair(item))
            continue;
          else if (identity.isMap(item)) {
            if (item.items.length > 1)
              onError2("Each pair must have its own sequence indicator");
            const pair = item.items[0] || new Pair.Pair(new Scalar.Scalar(null));
            if (item.commentBefore)
              pair.key.commentBefore = pair.key.commentBefore ? `${item.commentBefore}
${pair.key.commentBefore}` : item.commentBefore;
            if (item.comment) {
              const cn = pair.value ?? pair.key;
              cn.comment = cn.comment ? `${item.comment}
${cn.comment}` : item.comment;
            }
            item = pair;
          }
          seq.items[i] = identity.isPair(item) ? item : new Pair.Pair(item);
        }
      } else
        onError2("Expected a sequence for this tag");
      return seq;
    }
    function createPairs(schema, iterable, ctx) {
      const { replacer } = ctx;
      const pairs2 = new YAMLSeq.YAMLSeq(schema);
      pairs2.tag = "tag:yaml.org,2002:pairs";
      let i = 0;
      if (iterable && Symbol.iterator in Object(iterable))
        for (let it of iterable) {
          if (typeof replacer === "function")
            it = replacer.call(iterable, String(i++), it);
          let key, value;
          if (Array.isArray(it)) {
            if (it.length === 2) {
              key = it[0];
              value = it[1];
            } else
              throw new TypeError(`Expected [key, value] tuple: ${it}`);
          } else if (it && it instanceof Object) {
            const keys = Object.keys(it);
            if (keys.length === 1) {
              key = keys[0];
              value = it[key];
            } else {
              throw new TypeError(`Expected tuple with one key, not ${keys.length} keys`);
            }
          } else {
            key = it;
          }
          pairs2.items.push(Pair.createPair(key, value, ctx));
        }
      return pairs2;
    }
    var pairs = {
      collection: "seq",
      default: false,
      tag: "tag:yaml.org,2002:pairs",
      resolve: resolvePairs,
      createNode: createPairs
    };
    exports2.createPairs = createPairs;
    exports2.pairs = pairs;
    exports2.resolvePairs = resolvePairs;
  }
});

// ../../node_modules/yaml/dist/schema/yaml-1.1/omap.js
var require_omap = __commonJS({
  "../../node_modules/yaml/dist/schema/yaml-1.1/omap.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var toJS = require_toJS();
    var YAMLMap = require_YAMLMap();
    var YAMLSeq = require_YAMLSeq();
    var pairs = require_pairs();
    var YAMLOMap = class _YAMLOMap extends YAMLSeq.YAMLSeq {
      constructor() {
        super();
        this.add = YAMLMap.YAMLMap.prototype.add.bind(this);
        this.delete = YAMLMap.YAMLMap.prototype.delete.bind(this);
        this.get = YAMLMap.YAMLMap.prototype.get.bind(this);
        this.has = YAMLMap.YAMLMap.prototype.has.bind(this);
        this.set = YAMLMap.YAMLMap.prototype.set.bind(this);
        this.tag = _YAMLOMap.tag;
      }
      /**
       * If `ctx` is given, the return type is actually `Map<unknown, unknown>`,
       * but TypeScript won't allow widening the signature of a child method.
       */
      toJSON(_, ctx) {
        if (!ctx)
          return super.toJSON(_);
        const map = /* @__PURE__ */ new Map();
        if (ctx?.onCreate)
          ctx.onCreate(map);
        for (const pair of this.items) {
          let key, value;
          if (identity.isPair(pair)) {
            key = toJS.toJS(pair.key, "", ctx);
            value = toJS.toJS(pair.value, key, ctx);
          } else {
            key = toJS.toJS(pair, "", ctx);
          }
          if (map.has(key))
            throw new Error("Ordered maps must not include duplicate keys");
          map.set(key, value);
        }
        return map;
      }
      static from(schema, iterable, ctx) {
        const pairs$1 = pairs.createPairs(schema, iterable, ctx);
        const omap2 = new this();
        omap2.items = pairs$1.items;
        return omap2;
      }
    };
    YAMLOMap.tag = "tag:yaml.org,2002:omap";
    var omap = {
      collection: "seq",
      identify: (value) => value instanceof Map,
      nodeClass: YAMLOMap,
      default: false,
      tag: "tag:yaml.org,2002:omap",
      resolve(seq, onError2) {
        const pairs$1 = pairs.resolvePairs(seq, onError2);
        const seenKeys = [];
        for (const { key } of pairs$1.items) {
          if (identity.isScalar(key)) {
            if (seenKeys.includes(key.value)) {
              onError2(`Ordered maps must not include duplicate keys: ${key.value}`);
            } else {
              seenKeys.push(key.value);
            }
          }
        }
        return Object.assign(new YAMLOMap(), pairs$1);
      },
      createNode: (schema, iterable, ctx) => YAMLOMap.from(schema, iterable, ctx)
    };
    exports2.YAMLOMap = YAMLOMap;
    exports2.omap = omap;
  }
});

// ../../node_modules/yaml/dist/schema/yaml-1.1/bool.js
var require_bool2 = __commonJS({
  "../../node_modules/yaml/dist/schema/yaml-1.1/bool.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var Scalar = require_Scalar();
    function boolStringify({ value, source }, ctx) {
      const boolObj = value ? trueTag : falseTag;
      if (source && boolObj.test.test(source))
        return source;
      return value ? ctx.options.trueStr : ctx.options.falseStr;
    }
    var trueTag = {
      identify: (value) => value === true,
      default: true,
      tag: "tag:yaml.org,2002:bool",
      test: /^(?:Y|y|[Yy]es|YES|[Tt]rue|TRUE|[Oo]n|ON)$/,
      resolve: () => new Scalar.Scalar(true),
      stringify: boolStringify
    };
    var falseTag = {
      identify: (value) => value === false,
      default: true,
      tag: "tag:yaml.org,2002:bool",
      test: /^(?:N|n|[Nn]o|NO|[Ff]alse|FALSE|[Oo]ff|OFF)$/,
      resolve: () => new Scalar.Scalar(false),
      stringify: boolStringify
    };
    exports2.falseTag = falseTag;
    exports2.trueTag = trueTag;
  }
});

// ../../node_modules/yaml/dist/schema/yaml-1.1/float.js
var require_float2 = __commonJS({
  "../../node_modules/yaml/dist/schema/yaml-1.1/float.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var Scalar = require_Scalar();
    var stringifyNumber = require_stringifyNumber();
    var floatNaN = {
      identify: (value) => typeof value === "number",
      default: true,
      tag: "tag:yaml.org,2002:float",
      test: /^(?:[-+]?\.(?:inf|Inf|INF)|\.nan|\.NaN|\.NAN)$/,
      resolve: (str2) => str2.slice(-3).toLowerCase() === "nan" ? NaN : str2[0] === "-" ? Number.NEGATIVE_INFINITY : Number.POSITIVE_INFINITY,
      stringify: stringifyNumber.stringifyNumber
    };
    var floatExp = {
      identify: (value) => typeof value === "number",
      default: true,
      tag: "tag:yaml.org,2002:float",
      format: "EXP",
      test: /^[-+]?(?:[0-9][0-9_]*)?(?:\.[0-9_]*)?[eE][-+]?[0-9]+$/,
      resolve: (str2) => parseFloat(str2.replace(/_/g, "")),
      stringify(node) {
        const num = Number(node.value);
        return isFinite(num) ? num.toExponential() : stringifyNumber.stringifyNumber(node);
      }
    };
    var float = {
      identify: (value) => typeof value === "number",
      default: true,
      tag: "tag:yaml.org,2002:float",
      test: /^[-+]?(?:[0-9][0-9_]*)?\.[0-9_]*$/,
      resolve(str2) {
        const node = new Scalar.Scalar(parseFloat(str2.replace(/_/g, "")));
        const dot = str2.indexOf(".");
        if (dot !== -1) {
          const f = str2.substring(dot + 1).replace(/_/g, "");
          if (f[f.length - 1] === "0")
            node.minFractionDigits = f.length;
        }
        return node;
      },
      stringify: stringifyNumber.stringifyNumber
    };
    exports2.float = float;
    exports2.floatExp = floatExp;
    exports2.floatNaN = floatNaN;
  }
});

// ../../node_modules/yaml/dist/schema/yaml-1.1/int.js
var require_int2 = __commonJS({
  "../../node_modules/yaml/dist/schema/yaml-1.1/int.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var stringifyNumber = require_stringifyNumber();
    var intIdentify = (value) => typeof value === "bigint" || Number.isInteger(value);
    function intResolve(str2, offset, radix, { intAsBigInt }) {
      const sign = str2[0];
      if (sign === "-" || sign === "+")
        offset += 1;
      str2 = str2.substring(offset).replace(/_/g, "");
      if (intAsBigInt) {
        switch (radix) {
          case 2:
            str2 = `0b${str2}`;
            break;
          case 8:
            str2 = `0o${str2}`;
            break;
          case 16:
            str2 = `0x${str2}`;
            break;
        }
        const n2 = BigInt(str2);
        return sign === "-" ? BigInt(-1) * n2 : n2;
      }
      const n = parseInt(str2, radix);
      return sign === "-" ? -1 * n : n;
    }
    function intStringify(node, radix, prefix) {
      const { value } = node;
      if (intIdentify(value)) {
        const str2 = value.toString(radix);
        return value < 0 ? "-" + prefix + str2.substr(1) : prefix + str2;
      }
      return stringifyNumber.stringifyNumber(node);
    }
    var intBin = {
      identify: intIdentify,
      default: true,
      tag: "tag:yaml.org,2002:int",
      format: "BIN",
      test: /^[-+]?0b[0-1_]+$/,
      resolve: (str2, _onError, opt) => intResolve(str2, 2, 2, opt),
      stringify: (node) => intStringify(node, 2, "0b")
    };
    var intOct = {
      identify: intIdentify,
      default: true,
      tag: "tag:yaml.org,2002:int",
      format: "OCT",
      test: /^[-+]?0[0-7_]+$/,
      resolve: (str2, _onError, opt) => intResolve(str2, 1, 8, opt),
      stringify: (node) => intStringify(node, 8, "0")
    };
    var int = {
      identify: intIdentify,
      default: true,
      tag: "tag:yaml.org,2002:int",
      test: /^[-+]?[0-9][0-9_]*$/,
      resolve: (str2, _onError, opt) => intResolve(str2, 0, 10, opt),
      stringify: stringifyNumber.stringifyNumber
    };
    var intHex = {
      identify: intIdentify,
      default: true,
      tag: "tag:yaml.org,2002:int",
      format: "HEX",
      test: /^[-+]?0x[0-9a-fA-F_]+$/,
      resolve: (str2, _onError, opt) => intResolve(str2, 2, 16, opt),
      stringify: (node) => intStringify(node, 16, "0x")
    };
    exports2.int = int;
    exports2.intBin = intBin;
    exports2.intHex = intHex;
    exports2.intOct = intOct;
  }
});

// ../../node_modules/yaml/dist/schema/yaml-1.1/set.js
var require_set = __commonJS({
  "../../node_modules/yaml/dist/schema/yaml-1.1/set.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var Pair = require_Pair();
    var YAMLMap = require_YAMLMap();
    var YAMLSet = class _YAMLSet extends YAMLMap.YAMLMap {
      constructor(schema) {
        super(schema);
        this.tag = _YAMLSet.tag;
      }
      add(key) {
        let pair;
        if (identity.isPair(key))
          pair = key;
        else if (key && typeof key === "object" && "key" in key && "value" in key && key.value === null)
          pair = new Pair.Pair(key.key, null);
        else
          pair = new Pair.Pair(key, null);
        const prev = YAMLMap.findPair(this.items, pair.key);
        if (!prev)
          this.items.push(pair);
      }
      /**
       * If `keepPair` is `true`, returns the Pair matching `key`.
       * Otherwise, returns the value of that Pair's key.
       */
      get(key, keepPair) {
        const pair = YAMLMap.findPair(this.items, key);
        return !keepPair && identity.isPair(pair) ? identity.isScalar(pair.key) ? pair.key.value : pair.key : pair;
      }
      set(key, value) {
        if (typeof value !== "boolean")
          throw new Error(`Expected boolean value for set(key, value) in a YAML set, not ${typeof value}`);
        const prev = YAMLMap.findPair(this.items, key);
        if (prev && !value) {
          this.items.splice(this.items.indexOf(prev), 1);
        } else if (!prev && value) {
          this.items.push(new Pair.Pair(key));
        }
      }
      toJSON(_, ctx) {
        return super.toJSON(_, ctx, Set);
      }
      toString(ctx, onComment, onChompKeep) {
        if (!ctx)
          return JSON.stringify(this);
        if (this.hasAllNullValues(true))
          return super.toString(Object.assign({}, ctx, { allNullValues: true }), onComment, onChompKeep);
        else
          throw new Error("Set items must all have null values");
      }
      static from(schema, iterable, ctx) {
        const { replacer } = ctx;
        const set2 = new this(schema);
        if (iterable && Symbol.iterator in Object(iterable))
          for (let value of iterable) {
            if (typeof replacer === "function")
              value = replacer.call(iterable, value, value);
            set2.items.push(Pair.createPair(value, null, ctx));
          }
        return set2;
      }
    };
    YAMLSet.tag = "tag:yaml.org,2002:set";
    var set = {
      collection: "map",
      identify: (value) => value instanceof Set,
      nodeClass: YAMLSet,
      default: false,
      tag: "tag:yaml.org,2002:set",
      createNode: (schema, iterable, ctx) => YAMLSet.from(schema, iterable, ctx),
      resolve(map, onError2) {
        if (identity.isMap(map)) {
          if (map.hasAllNullValues(true))
            return Object.assign(new YAMLSet(), map);
          else
            onError2("Set items must all have null values");
        } else
          onError2("Expected a mapping for this tag");
        return map;
      }
    };
    exports2.YAMLSet = YAMLSet;
    exports2.set = set;
  }
});

// ../../node_modules/yaml/dist/schema/yaml-1.1/timestamp.js
var require_timestamp = __commonJS({
  "../../node_modules/yaml/dist/schema/yaml-1.1/timestamp.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var stringifyNumber = require_stringifyNumber();
    function parseSexagesimal(str2, asBigInt) {
      const sign = str2[0];
      const parts = sign === "-" || sign === "+" ? str2.substring(1) : str2;
      const num = (n) => asBigInt ? BigInt(n) : Number(n);
      const res = parts.replace(/_/g, "").split(":").reduce((res2, p) => res2 * num(60) + num(p), num(0));
      return sign === "-" ? num(-1) * res : res;
    }
    function stringifySexagesimal(node) {
      let { value } = node;
      let num = (n) => n;
      if (typeof value === "bigint")
        num = (n) => BigInt(n);
      else if (isNaN(value) || !isFinite(value))
        return stringifyNumber.stringifyNumber(node);
      let sign = "";
      if (value < 0) {
        sign = "-";
        value *= num(-1);
      }
      const _60 = num(60);
      const parts = [value % _60];
      if (value < 60) {
        parts.unshift(0);
      } else {
        value = (value - parts[0]) / _60;
        parts.unshift(value % _60);
        if (value >= 60) {
          value = (value - parts[0]) / _60;
          parts.unshift(value);
        }
      }
      return sign + parts.map((n) => String(n).padStart(2, "0")).join(":").replace(/000000\d*$/, "");
    }
    var intTime = {
      identify: (value) => typeof value === "bigint" || Number.isInteger(value),
      default: true,
      tag: "tag:yaml.org,2002:int",
      format: "TIME",
      test: /^[-+]?[0-9][0-9_]*(?::[0-5]?[0-9])+$/,
      resolve: (str2, _onError, { intAsBigInt }) => parseSexagesimal(str2, intAsBigInt),
      stringify: stringifySexagesimal
    };
    var floatTime = {
      identify: (value) => typeof value === "number",
      default: true,
      tag: "tag:yaml.org,2002:float",
      format: "TIME",
      test: /^[-+]?[0-9][0-9_]*(?::[0-5]?[0-9])+\.[0-9_]*$/,
      resolve: (str2) => parseSexagesimal(str2, false),
      stringify: stringifySexagesimal
    };
    var timestamp = {
      identify: (value) => value instanceof Date,
      default: true,
      tag: "tag:yaml.org,2002:timestamp",
      // If the time zone is omitted, the timestamp is assumed to be specified in UTC. The time part
      // may be omitted altogether, resulting in a date format. In such a case, the time part is
      // assumed to be 00:00:00Z (start of day, UTC).
      test: RegExp("^([0-9]{4})-([0-9]{1,2})-([0-9]{1,2})(?:(?:t|T|[ \\t]+)([0-9]{1,2}):([0-9]{1,2}):([0-9]{1,2}(\\.[0-9]+)?)(?:[ \\t]*(Z|[-+][012]?[0-9](?::[0-9]{2})?))?)?$"),
      resolve(str2) {
        const match = str2.match(timestamp.test);
        if (!match)
          throw new Error("!!timestamp expects a date, starting with yyyy-mm-dd");
        const [, year, month, day, hour, minute, second] = match.map(Number);
        const millisec = match[7] ? Number((match[7] + "00").substr(1, 3)) : 0;
        let date = Date.UTC(year, month - 1, day, hour || 0, minute || 0, second || 0, millisec);
        const tz = match[8];
        if (tz && tz !== "Z") {
          let d = parseSexagesimal(tz, false);
          if (Math.abs(d) < 30)
            d *= 60;
          date -= 6e4 * d;
        }
        return new Date(date);
      },
      stringify: ({ value }) => value?.toISOString().replace(/(T00:00:00)?\.000Z$/, "") ?? ""
    };
    exports2.floatTime = floatTime;
    exports2.intTime = intTime;
    exports2.timestamp = timestamp;
  }
});

// ../../node_modules/yaml/dist/schema/yaml-1.1/schema.js
var require_schema3 = __commonJS({
  "../../node_modules/yaml/dist/schema/yaml-1.1/schema.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var map = require_map();
    var _null = require_null();
    var seq = require_seq();
    var string = require_string();
    var binary = require_binary();
    var bool = require_bool2();
    var float = require_float2();
    var int = require_int2();
    var merge = require_merge();
    var omap = require_omap();
    var pairs = require_pairs();
    var set = require_set();
    var timestamp = require_timestamp();
    var schema = [
      map.map,
      seq.seq,
      string.string,
      _null.nullTag,
      bool.trueTag,
      bool.falseTag,
      int.intBin,
      int.intOct,
      int.int,
      int.intHex,
      float.floatNaN,
      float.floatExp,
      float.float,
      binary.binary,
      merge.merge,
      omap.omap,
      pairs.pairs,
      set.set,
      timestamp.intTime,
      timestamp.floatTime,
      timestamp.timestamp
    ];
    exports2.schema = schema;
  }
});

// ../../node_modules/yaml/dist/schema/tags.js
var require_tags = __commonJS({
  "../../node_modules/yaml/dist/schema/tags.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var map = require_map();
    var _null = require_null();
    var seq = require_seq();
    var string = require_string();
    var bool = require_bool();
    var float = require_float();
    var int = require_int();
    var schema = require_schema();
    var schema$1 = require_schema2();
    var binary = require_binary();
    var merge = require_merge();
    var omap = require_omap();
    var pairs = require_pairs();
    var schema$2 = require_schema3();
    var set = require_set();
    var timestamp = require_timestamp();
    var schemas = /* @__PURE__ */ new Map([
      ["core", schema.schema],
      ["failsafe", [map.map, seq.seq, string.string]],
      ["json", schema$1.schema],
      ["yaml11", schema$2.schema],
      ["yaml-1.1", schema$2.schema]
    ]);
    var tagsByName = {
      binary: binary.binary,
      bool: bool.boolTag,
      float: float.float,
      floatExp: float.floatExp,
      floatNaN: float.floatNaN,
      floatTime: timestamp.floatTime,
      int: int.int,
      intHex: int.intHex,
      intOct: int.intOct,
      intTime: timestamp.intTime,
      map: map.map,
      merge: merge.merge,
      null: _null.nullTag,
      omap: omap.omap,
      pairs: pairs.pairs,
      seq: seq.seq,
      set: set.set,
      timestamp: timestamp.timestamp
    };
    var coreKnownTags = {
      "tag:yaml.org,2002:binary": binary.binary,
      "tag:yaml.org,2002:merge": merge.merge,
      "tag:yaml.org,2002:omap": omap.omap,
      "tag:yaml.org,2002:pairs": pairs.pairs,
      "tag:yaml.org,2002:set": set.set,
      "tag:yaml.org,2002:timestamp": timestamp.timestamp
    };
    function getTags(customTags, schemaName, addMergeTag) {
      const schemaTags = schemas.get(schemaName);
      if (schemaTags && !customTags) {
        return addMergeTag && !schemaTags.includes(merge.merge) ? schemaTags.concat(merge.merge) : schemaTags.slice();
      }
      let tags = schemaTags;
      if (!tags) {
        if (Array.isArray(customTags))
          tags = [];
        else {
          const keys = Array.from(schemas.keys()).filter((key) => key !== "yaml11").map((key) => JSON.stringify(key)).join(", ");
          throw new Error(`Unknown schema "${schemaName}"; use one of ${keys} or define customTags array`);
        }
      }
      if (Array.isArray(customTags)) {
        for (const tag of customTags)
          tags = tags.concat(tag);
      } else if (typeof customTags === "function") {
        tags = customTags(tags.slice());
      }
      if (addMergeTag)
        tags = tags.concat(merge.merge);
      return tags.reduce((tags2, tag) => {
        const tagObj = typeof tag === "string" ? tagsByName[tag] : tag;
        if (!tagObj) {
          const tagName = JSON.stringify(tag);
          const keys = Object.keys(tagsByName).map((key) => JSON.stringify(key)).join(", ");
          throw new Error(`Unknown custom tag ${tagName}; use one of ${keys}`);
        }
        if (!tags2.includes(tagObj))
          tags2.push(tagObj);
        return tags2;
      }, []);
    }
    exports2.coreKnownTags = coreKnownTags;
    exports2.getTags = getTags;
  }
});

// ../../node_modules/yaml/dist/schema/Schema.js
var require_Schema = __commonJS({
  "../../node_modules/yaml/dist/schema/Schema.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var map = require_map();
    var seq = require_seq();
    var string = require_string();
    var tags = require_tags();
    var sortMapEntriesByKey = (a, b) => a.key < b.key ? -1 : a.key > b.key ? 1 : 0;
    var Schema = class _Schema {
      constructor({ compat, customTags, merge, resolveKnownTags, schema, sortMapEntries, toStringDefaults }) {
        this.compat = Array.isArray(compat) ? tags.getTags(compat, "compat") : compat ? tags.getTags(null, compat) : null;
        this.name = typeof schema === "string" && schema || "core";
        this.knownTags = resolveKnownTags ? tags.coreKnownTags : {};
        this.tags = tags.getTags(customTags, this.name, merge);
        this.toStringOptions = toStringDefaults ?? null;
        Object.defineProperty(this, identity.MAP, { value: map.map });
        Object.defineProperty(this, identity.SCALAR, { value: string.string });
        Object.defineProperty(this, identity.SEQ, { value: seq.seq });
        this.sortMapEntries = typeof sortMapEntries === "function" ? sortMapEntries : sortMapEntries === true ? sortMapEntriesByKey : null;
      }
      clone() {
        const copy = Object.create(_Schema.prototype, Object.getOwnPropertyDescriptors(this));
        copy.tags = this.tags.slice();
        return copy;
      }
    };
    exports2.Schema = Schema;
  }
});

// ../../node_modules/yaml/dist/stringify/stringifyDocument.js
var require_stringifyDocument = __commonJS({
  "../../node_modules/yaml/dist/stringify/stringifyDocument.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var stringify = require_stringify();
    var stringifyComment = require_stringifyComment();
    function stringifyDocument(doc, options) {
      const lines = [];
      let hasDirectives = options.directives === true;
      if (options.directives !== false && doc.directives) {
        const dir = doc.directives.toString(doc);
        if (dir) {
          lines.push(dir);
          hasDirectives = true;
        } else if (doc.directives.docStart)
          hasDirectives = true;
      }
      if (hasDirectives)
        lines.push("---");
      const ctx = stringify.createStringifyContext(doc, options);
      const { commentString } = ctx.options;
      if (doc.commentBefore) {
        if (lines.length !== 1)
          lines.unshift("");
        const cs = commentString(doc.commentBefore);
        lines.unshift(stringifyComment.indentComment(cs, ""));
      }
      let chompKeep = false;
      let contentComment = null;
      if (doc.contents) {
        if (identity.isNode(doc.contents)) {
          if (doc.contents.spaceBefore && hasDirectives)
            lines.push("");
          if (doc.contents.commentBefore) {
            const cs = commentString(doc.contents.commentBefore);
            lines.push(stringifyComment.indentComment(cs, ""));
          }
          ctx.forceBlockIndent = !!doc.comment;
          contentComment = doc.contents.comment;
        }
        const onChompKeep = contentComment ? void 0 : () => chompKeep = true;
        let body = stringify.stringify(doc.contents, ctx, () => contentComment = null, onChompKeep);
        if (contentComment)
          body += stringifyComment.lineComment(body, "", commentString(contentComment));
        if ((body[0] === "|" || body[0] === ">") && lines[lines.length - 1] === "---") {
          lines[lines.length - 1] = `--- ${body}`;
        } else
          lines.push(body);
      } else {
        lines.push(stringify.stringify(doc.contents, ctx));
      }
      if (doc.directives?.docEnd) {
        if (doc.comment) {
          const cs = commentString(doc.comment);
          if (cs.includes("\n")) {
            lines.push("...");
            lines.push(stringifyComment.indentComment(cs, ""));
          } else {
            lines.push(`... ${cs}`);
          }
        } else {
          lines.push("...");
        }
      } else {
        let dc = doc.comment;
        if (dc && chompKeep)
          dc = dc.replace(/^\n+/, "");
        if (dc) {
          if ((!chompKeep || contentComment) && lines[lines.length - 1] !== "")
            lines.push("");
          lines.push(stringifyComment.indentComment(commentString(dc), ""));
        }
      }
      return lines.join("\n") + "\n";
    }
    exports2.stringifyDocument = stringifyDocument;
  }
});

// ../../node_modules/yaml/dist/doc/Document.js
var require_Document = __commonJS({
  "../../node_modules/yaml/dist/doc/Document.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var Alias = require_Alias();
    var Collection = require_Collection();
    var identity = require_identity();
    var Pair = require_Pair();
    var toJS = require_toJS();
    var Schema = require_Schema();
    var stringifyDocument = require_stringifyDocument();
    var anchors = require_anchors();
    var applyReviver = require_applyReviver();
    var createNode = require_createNode();
    var directives = require_directives();
    var Document = class _Document {
      constructor(value, replacer, options) {
        this.commentBefore = null;
        this.comment = null;
        this.errors = [];
        this.warnings = [];
        Object.defineProperty(this, identity.NODE_TYPE, { value: identity.DOC });
        let _replacer = null;
        if (typeof replacer === "function" || Array.isArray(replacer)) {
          _replacer = replacer;
        } else if (options === void 0 && replacer) {
          options = replacer;
          replacer = void 0;
        }
        const opt = Object.assign({
          intAsBigInt: false,
          keepSourceTokens: false,
          logLevel: "warn",
          prettyErrors: true,
          strict: true,
          stringKeys: false,
          uniqueKeys: true,
          version: "1.2"
        }, options);
        this.options = opt;
        let { version } = opt;
        if (options?._directives) {
          this.directives = options._directives.atDocument();
          if (this.directives.yaml.explicit)
            version = this.directives.yaml.version;
        } else
          this.directives = new directives.Directives({ version });
        this.setSchema(version, options);
        this.contents = value === void 0 ? null : this.createNode(value, _replacer, options);
      }
      /**
       * Create a deep copy of this Document and its contents.
       *
       * Custom Node values that inherit from `Object` still refer to their original instances.
       */
      clone() {
        const copy = Object.create(_Document.prototype, {
          [identity.NODE_TYPE]: { value: identity.DOC }
        });
        copy.commentBefore = this.commentBefore;
        copy.comment = this.comment;
        copy.errors = this.errors.slice();
        copy.warnings = this.warnings.slice();
        copy.options = Object.assign({}, this.options);
        if (this.directives)
          copy.directives = this.directives.clone();
        copy.schema = this.schema.clone();
        copy.contents = identity.isNode(this.contents) ? this.contents.clone(copy.schema) : this.contents;
        if (this.range)
          copy.range = this.range.slice();
        return copy;
      }
      /** Adds a value to the document. */
      add(value) {
        if (assertCollection(this.contents))
          this.contents.add(value);
      }
      /** Adds a value to the document. */
      addIn(path, value) {
        if (assertCollection(this.contents))
          this.contents.addIn(path, value);
      }
      /**
       * Create a new `Alias` node, ensuring that the target `node` has the required anchor.
       *
       * If `node` already has an anchor, `name` is ignored.
       * Otherwise, the `node.anchor` value will be set to `name`,
       * or if an anchor with that name is already present in the document,
       * `name` will be used as a prefix for a new unique anchor.
       * If `name` is undefined, the generated anchor will use 'a' as a prefix.
       */
      createAlias(node, name) {
        if (!node.anchor) {
          const prev = anchors.anchorNames(this);
          node.anchor = // eslint-disable-next-line @typescript-eslint/prefer-nullish-coalescing
          !name || prev.has(name) ? anchors.findNewAnchor(name || "a", prev) : name;
        }
        return new Alias.Alias(node.anchor);
      }
      createNode(value, replacer, options) {
        let _replacer = void 0;
        if (typeof replacer === "function") {
          value = replacer.call({ "": value }, "", value);
          _replacer = replacer;
        } else if (Array.isArray(replacer)) {
          const keyToStr = (v) => typeof v === "number" || v instanceof String || v instanceof Number;
          const asStr = replacer.filter(keyToStr).map(String);
          if (asStr.length > 0)
            replacer = replacer.concat(asStr);
          _replacer = replacer;
        } else if (options === void 0 && replacer) {
          options = replacer;
          replacer = void 0;
        }
        const { aliasDuplicateObjects, anchorPrefix, flow, keepUndefined, onTagObj, tag } = options ?? {};
        const { onAnchor, setAnchors, sourceObjects } = anchors.createNodeAnchors(
          this,
          // eslint-disable-next-line @typescript-eslint/prefer-nullish-coalescing
          anchorPrefix || "a"
        );
        const ctx = {
          aliasDuplicateObjects: aliasDuplicateObjects ?? true,
          keepUndefined: keepUndefined ?? false,
          onAnchor,
          onTagObj,
          replacer: _replacer,
          schema: this.schema,
          sourceObjects
        };
        const node = createNode.createNode(value, tag, ctx);
        if (flow && identity.isCollection(node))
          node.flow = true;
        setAnchors();
        return node;
      }
      /**
       * Convert a key and a value into a `Pair` using the current schema,
       * recursively wrapping all values as `Scalar` or `Collection` nodes.
       */
      createPair(key, value, options = {}) {
        const k = this.createNode(key, null, options);
        const v = this.createNode(value, null, options);
        return new Pair.Pair(k, v);
      }
      /**
       * Removes a value from the document.
       * @returns `true` if the item was found and removed.
       */
      delete(key) {
        return assertCollection(this.contents) ? this.contents.delete(key) : false;
      }
      /**
       * Removes a value from the document.
       * @returns `true` if the item was found and removed.
       */
      deleteIn(path) {
        if (Collection.isEmptyPath(path)) {
          if (this.contents == null)
            return false;
          this.contents = null;
          return true;
        }
        return assertCollection(this.contents) ? this.contents.deleteIn(path) : false;
      }
      /**
       * Returns item at `key`, or `undefined` if not found. By default unwraps
       * scalar values from their surrounding node; to disable set `keepScalar` to
       * `true` (collections are always returned intact).
       */
      get(key, keepScalar) {
        return identity.isCollection(this.contents) ? this.contents.get(key, keepScalar) : void 0;
      }
      /**
       * Returns item at `path`, or `undefined` if not found. By default unwraps
       * scalar values from their surrounding node; to disable set `keepScalar` to
       * `true` (collections are always returned intact).
       */
      getIn(path, keepScalar) {
        if (Collection.isEmptyPath(path))
          return !keepScalar && identity.isScalar(this.contents) ? this.contents.value : this.contents;
        return identity.isCollection(this.contents) ? this.contents.getIn(path, keepScalar) : void 0;
      }
      /**
       * Checks if the document includes a value with the key `key`.
       */
      has(key) {
        return identity.isCollection(this.contents) ? this.contents.has(key) : false;
      }
      /**
       * Checks if the document includes a value at `path`.
       */
      hasIn(path) {
        if (Collection.isEmptyPath(path))
          return this.contents !== void 0;
        return identity.isCollection(this.contents) ? this.contents.hasIn(path) : false;
      }
      /**
       * Sets a value in this document. For `!!set`, `value` needs to be a
       * boolean to add/remove the item from the set.
       */
      set(key, value) {
        if (this.contents == null) {
          this.contents = Collection.collectionFromPath(this.schema, [key], value);
        } else if (assertCollection(this.contents)) {
          this.contents.set(key, value);
        }
      }
      /**
       * Sets a value in this document. For `!!set`, `value` needs to be a
       * boolean to add/remove the item from the set.
       */
      setIn(path, value) {
        if (Collection.isEmptyPath(path)) {
          this.contents = value;
        } else if (this.contents == null) {
          this.contents = Collection.collectionFromPath(this.schema, Array.from(path), value);
        } else if (assertCollection(this.contents)) {
          this.contents.setIn(path, value);
        }
      }
      /**
       * Change the YAML version and schema used by the document.
       * A `null` version disables support for directives, explicit tags, anchors, and aliases.
       * It also requires the `schema` option to be given as a `Schema` instance value.
       *
       * Overrides all previously set schema options.
       */
      setSchema(version, options = {}) {
        if (typeof version === "number")
          version = String(version);
        let opt;
        switch (version) {
          case "1.1":
            if (this.directives)
              this.directives.yaml.version = "1.1";
            else
              this.directives = new directives.Directives({ version: "1.1" });
            opt = { resolveKnownTags: false, schema: "yaml-1.1" };
            break;
          case "1.2":
          case "next":
            if (this.directives)
              this.directives.yaml.version = version;
            else
              this.directives = new directives.Directives({ version });
            opt = { resolveKnownTags: true, schema: "core" };
            break;
          case null:
            if (this.directives)
              delete this.directives;
            opt = null;
            break;
          default: {
            const sv = JSON.stringify(version);
            throw new Error(`Expected '1.1', '1.2' or null as first argument, but found: ${sv}`);
          }
        }
        if (options.schema instanceof Object)
          this.schema = options.schema;
        else if (opt)
          this.schema = new Schema.Schema(Object.assign(opt, options));
        else
          throw new Error(`With a null YAML version, the { schema: Schema } option is required`);
      }
      // json & jsonArg are only used from toJSON()
      toJS({ json, jsonArg, mapAsMap, maxAliasCount, onAnchor, reviver } = {}) {
        const ctx = {
          anchors: /* @__PURE__ */ new Map(),
          doc: this,
          keep: !json,
          mapAsMap: mapAsMap === true,
          mapKeyWarned: false,
          maxAliasCount: typeof maxAliasCount === "number" ? maxAliasCount : 100
        };
        const res = toJS.toJS(this.contents, jsonArg ?? "", ctx);
        if (typeof onAnchor === "function")
          for (const { count, res: res2 } of ctx.anchors.values())
            onAnchor(res2, count);
        return typeof reviver === "function" ? applyReviver.applyReviver(reviver, { "": res }, "", res) : res;
      }
      /**
       * A JSON representation of the document `contents`.
       *
       * @param jsonArg Used by `JSON.stringify` to indicate the array index or
       *   property name.
       */
      toJSON(jsonArg, onAnchor) {
        return this.toJS({ json: true, jsonArg, mapAsMap: false, onAnchor });
      }
      /** A YAML representation of the document. */
      toString(options = {}) {
        if (this.errors.length > 0)
          throw new Error("Document with errors cannot be stringified");
        if ("indent" in options && (!Number.isInteger(options.indent) || Number(options.indent) <= 0)) {
          const s = JSON.stringify(options.indent);
          throw new Error(`"indent" option must be a positive integer, not ${s}`);
        }
        return stringifyDocument.stringifyDocument(this, options);
      }
    };
    function assertCollection(contents) {
      if (identity.isCollection(contents))
        return true;
      throw new Error("Expected a YAML collection as document contents");
    }
    exports2.Document = Document;
  }
});

// ../../node_modules/yaml/dist/errors.js
var require_errors = __commonJS({
  "../../node_modules/yaml/dist/errors.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var YAMLError = class extends Error {
      constructor(name, pos, code, message) {
        super();
        this.name = name;
        this.code = code;
        this.message = message;
        this.pos = pos;
      }
    };
    var YAMLParseError = class extends YAMLError {
      constructor(pos, code, message) {
        super("YAMLParseError", pos, code, message);
      }
    };
    var YAMLWarning = class extends YAMLError {
      constructor(pos, code, message) {
        super("YAMLWarning", pos, code, message);
      }
    };
    var prettifyError = (src, lc) => (error) => {
      if (error.pos[0] === -1)
        return;
      error.linePos = error.pos.map((pos) => lc.linePos(pos));
      const { line, col } = error.linePos[0];
      error.message += ` at line ${line}, column ${col}`;
      let ci = col - 1;
      let lineStr = src.substring(lc.lineStarts[line - 1], lc.lineStarts[line]).replace(/[\n\r]+$/, "");
      if (ci >= 60 && lineStr.length > 80) {
        const trimStart = Math.min(ci - 39, lineStr.length - 79);
        lineStr = "\u2026" + lineStr.substring(trimStart);
        ci -= trimStart - 1;
      }
      if (lineStr.length > 80)
        lineStr = lineStr.substring(0, 79) + "\u2026";
      if (line > 1 && /^ *$/.test(lineStr.substring(0, ci))) {
        let prev = src.substring(lc.lineStarts[line - 2], lc.lineStarts[line - 1]);
        if (prev.length > 80)
          prev = prev.substring(0, 79) + "\u2026\n";
        lineStr = prev + lineStr;
      }
      if (/[^ ]/.test(lineStr)) {
        let count = 1;
        const end = error.linePos[1];
        if (end?.line === line && end.col > col) {
          count = Math.max(1, Math.min(end.col - col, 80 - ci));
        }
        const pointer = " ".repeat(ci) + "^".repeat(count);
        error.message += `:

${lineStr}
${pointer}
`;
      }
    };
    exports2.YAMLError = YAMLError;
    exports2.YAMLParseError = YAMLParseError;
    exports2.YAMLWarning = YAMLWarning;
    exports2.prettifyError = prettifyError;
  }
});

// ../../node_modules/yaml/dist/compose/resolve-props.js
var require_resolve_props = __commonJS({
  "../../node_modules/yaml/dist/compose/resolve-props.js"(exports2) {
    "use strict";
    init_cjs_shims();
    function resolveProps(tokens, { flow, indicator, next, offset, onError: onError2, parentIndent, startOnNewline }) {
      let spaceBefore = false;
      let atNewline = startOnNewline;
      let hasSpace = startOnNewline;
      let comment = "";
      let commentSep = "";
      let hasNewline = false;
      let reqSpace = false;
      let tab = null;
      let anchor = null;
      let tag = null;
      let newlineAfterProp = null;
      let comma = null;
      let found = null;
      let start = null;
      for (const token of tokens) {
        if (reqSpace) {
          if (token.type !== "space" && token.type !== "newline" && token.type !== "comma")
            onError2(token.offset, "MISSING_CHAR", "Tags and anchors must be separated from the next token by white space");
          reqSpace = false;
        }
        if (tab) {
          if (atNewline && token.type !== "comment" && token.type !== "newline") {
            onError2(tab, "TAB_AS_INDENT", "Tabs are not allowed as indentation");
          }
          tab = null;
        }
        switch (token.type) {
          case "space":
            if (!flow && (indicator !== "doc-start" || next?.type !== "flow-collection") && token.source.includes("	")) {
              tab = token;
            }
            hasSpace = true;
            break;
          case "comment": {
            if (!hasSpace)
              onError2(token, "MISSING_CHAR", "Comments must be separated from other tokens by white space characters");
            const cb = token.source.substring(1) || " ";
            if (!comment)
              comment = cb;
            else
              comment += commentSep + cb;
            commentSep = "";
            atNewline = false;
            break;
          }
          case "newline":
            if (atNewline) {
              if (comment)
                comment += token.source;
              else if (!found || indicator !== "seq-item-ind")
                spaceBefore = true;
            } else
              commentSep += token.source;
            atNewline = true;
            hasNewline = true;
            if (anchor || tag)
              newlineAfterProp = token;
            hasSpace = true;
            break;
          case "anchor":
            if (anchor)
              onError2(token, "MULTIPLE_ANCHORS", "A node can have at most one anchor");
            if (token.source.endsWith(":"))
              onError2(token.offset + token.source.length - 1, "BAD_ALIAS", "Anchor ending in : is ambiguous", true);
            anchor = token;
            start ?? (start = token.offset);
            atNewline = false;
            hasSpace = false;
            reqSpace = true;
            break;
          case "tag": {
            if (tag)
              onError2(token, "MULTIPLE_TAGS", "A node can have at most one tag");
            tag = token;
            start ?? (start = token.offset);
            atNewline = false;
            hasSpace = false;
            reqSpace = true;
            break;
          }
          case indicator:
            if (anchor || tag)
              onError2(token, "BAD_PROP_ORDER", `Anchors and tags must be after the ${token.source} indicator`);
            if (found)
              onError2(token, "UNEXPECTED_TOKEN", `Unexpected ${token.source} in ${flow ?? "collection"}`);
            found = token;
            atNewline = indicator === "seq-item-ind" || indicator === "explicit-key-ind";
            hasSpace = false;
            break;
          case "comma":
            if (flow) {
              if (comma)
                onError2(token, "UNEXPECTED_TOKEN", `Unexpected , in ${flow}`);
              comma = token;
              atNewline = false;
              hasSpace = false;
              break;
            }
          // else fallthrough
          default:
            onError2(token, "UNEXPECTED_TOKEN", `Unexpected ${token.type} token`);
            atNewline = false;
            hasSpace = false;
        }
      }
      const last = tokens[tokens.length - 1];
      const end = last ? last.offset + last.source.length : offset;
      if (reqSpace && next && next.type !== "space" && next.type !== "newline" && next.type !== "comma" && (next.type !== "scalar" || next.source !== "")) {
        onError2(next.offset, "MISSING_CHAR", "Tags and anchors must be separated from the next token by white space");
      }
      if (tab && (atNewline && tab.indent <= parentIndent || next?.type === "block-map" || next?.type === "block-seq"))
        onError2(tab, "TAB_AS_INDENT", "Tabs are not allowed as indentation");
      return {
        comma,
        found,
        spaceBefore,
        comment,
        hasNewline,
        anchor,
        tag,
        newlineAfterProp,
        end,
        start: start ?? end
      };
    }
    exports2.resolveProps = resolveProps;
  }
});

// ../../node_modules/yaml/dist/compose/util-contains-newline.js
var require_util_contains_newline = __commonJS({
  "../../node_modules/yaml/dist/compose/util-contains-newline.js"(exports2) {
    "use strict";
    init_cjs_shims();
    function containsNewline(key) {
      if (!key)
        return null;
      switch (key.type) {
        case "alias":
        case "scalar":
        case "double-quoted-scalar":
        case "single-quoted-scalar":
          if (key.source.includes("\n"))
            return true;
          if (key.end) {
            for (const st of key.end)
              if (st.type === "newline")
                return true;
          }
          return false;
        case "flow-collection":
          for (const it of key.items) {
            for (const st of it.start)
              if (st.type === "newline")
                return true;
            if (it.sep) {
              for (const st of it.sep)
                if (st.type === "newline")
                  return true;
            }
            if (containsNewline(it.key) || containsNewline(it.value))
              return true;
          }
          return false;
        default:
          return true;
      }
    }
    exports2.containsNewline = containsNewline;
  }
});

// ../../node_modules/yaml/dist/compose/util-flow-indent-check.js
var require_util_flow_indent_check = __commonJS({
  "../../node_modules/yaml/dist/compose/util-flow-indent-check.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var utilContainsNewline = require_util_contains_newline();
    function flowIndentCheck(indent, fc, onError2) {
      if (fc?.type === "flow-collection") {
        const end = fc.end[0];
        if (end.indent === indent && (end.source === "]" || end.source === "}") && utilContainsNewline.containsNewline(fc)) {
          const msg = "Flow end indicator should be more indented than parent";
          onError2(end, "BAD_INDENT", msg, true);
        }
      }
    }
    exports2.flowIndentCheck = flowIndentCheck;
  }
});

// ../../node_modules/yaml/dist/compose/util-map-includes.js
var require_util_map_includes = __commonJS({
  "../../node_modules/yaml/dist/compose/util-map-includes.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    function mapIncludes(ctx, items, search) {
      const { uniqueKeys } = ctx.options;
      if (uniqueKeys === false)
        return false;
      const isEqual = typeof uniqueKeys === "function" ? uniqueKeys : (a, b) => a === b || identity.isScalar(a) && identity.isScalar(b) && a.value === b.value;
      return items.some((pair) => isEqual(pair.key, search));
    }
    exports2.mapIncludes = mapIncludes;
  }
});

// ../../node_modules/yaml/dist/compose/resolve-block-map.js
var require_resolve_block_map = __commonJS({
  "../../node_modules/yaml/dist/compose/resolve-block-map.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var Pair = require_Pair();
    var YAMLMap = require_YAMLMap();
    var resolveProps = require_resolve_props();
    var utilContainsNewline = require_util_contains_newline();
    var utilFlowIndentCheck = require_util_flow_indent_check();
    var utilMapIncludes = require_util_map_includes();
    var startColMsg = "All mapping items must start at the same column";
    function resolveBlockMap({ composeNode, composeEmptyNode }, ctx, bm, onError2, tag) {
      const NodeClass = tag?.nodeClass ?? YAMLMap.YAMLMap;
      const map = new NodeClass(ctx.schema);
      if (ctx.atRoot)
        ctx.atRoot = false;
      let offset = bm.offset;
      let commentEnd = null;
      for (const collItem of bm.items) {
        const { start, key, sep: sep3, value } = collItem;
        const keyProps = resolveProps.resolveProps(start, {
          indicator: "explicit-key-ind",
          next: key ?? sep3?.[0],
          offset,
          onError: onError2,
          parentIndent: bm.indent,
          startOnNewline: true
        });
        const implicitKey = !keyProps.found;
        if (implicitKey) {
          if (key) {
            if (key.type === "block-seq")
              onError2(offset, "BLOCK_AS_IMPLICIT_KEY", "A block sequence may not be used as an implicit map key");
            else if ("indent" in key && key.indent !== bm.indent)
              onError2(offset, "BAD_INDENT", startColMsg);
          }
          if (!keyProps.anchor && !keyProps.tag && !sep3) {
            commentEnd = keyProps.end;
            if (keyProps.comment) {
              if (map.comment)
                map.comment += "\n" + keyProps.comment;
              else
                map.comment = keyProps.comment;
            }
            continue;
          }
          if (keyProps.newlineAfterProp || utilContainsNewline.containsNewline(key)) {
            onError2(key ?? start[start.length - 1], "MULTILINE_IMPLICIT_KEY", "Implicit keys need to be on a single line");
          }
        } else if (keyProps.found?.indent !== bm.indent) {
          onError2(offset, "BAD_INDENT", startColMsg);
        }
        ctx.atKey = true;
        const keyStart = keyProps.end;
        const keyNode = key ? composeNode(ctx, key, keyProps, onError2) : composeEmptyNode(ctx, keyStart, start, null, keyProps, onError2);
        if (ctx.schema.compat)
          utilFlowIndentCheck.flowIndentCheck(bm.indent, key, onError2);
        ctx.atKey = false;
        if (utilMapIncludes.mapIncludes(ctx, map.items, keyNode))
          onError2(keyStart, "DUPLICATE_KEY", "Map keys must be unique");
        const valueProps = resolveProps.resolveProps(sep3 ?? [], {
          indicator: "map-value-ind",
          next: value,
          offset: keyNode.range[2],
          onError: onError2,
          parentIndent: bm.indent,
          startOnNewline: !key || key.type === "block-scalar"
        });
        offset = valueProps.end;
        if (valueProps.found) {
          if (implicitKey) {
            if (value?.type === "block-map" && !valueProps.hasNewline)
              onError2(offset, "BLOCK_AS_IMPLICIT_KEY", "Nested mappings are not allowed in compact mappings");
            if (ctx.options.strict && keyProps.start < valueProps.found.offset - 1024)
              onError2(keyNode.range, "KEY_OVER_1024_CHARS", "The : indicator must be at most 1024 chars after the start of an implicit block mapping key");
          }
          const valueNode = value ? composeNode(ctx, value, valueProps, onError2) : composeEmptyNode(ctx, offset, sep3, null, valueProps, onError2);
          if (ctx.schema.compat)
            utilFlowIndentCheck.flowIndentCheck(bm.indent, value, onError2);
          offset = valueNode.range[2];
          const pair = new Pair.Pair(keyNode, valueNode);
          if (ctx.options.keepSourceTokens)
            pair.srcToken = collItem;
          map.items.push(pair);
        } else {
          if (implicitKey)
            onError2(keyNode.range, "MISSING_CHAR", "Implicit map keys need to be followed by map values");
          if (valueProps.comment) {
            if (keyNode.comment)
              keyNode.comment += "\n" + valueProps.comment;
            else
              keyNode.comment = valueProps.comment;
          }
          const pair = new Pair.Pair(keyNode);
          if (ctx.options.keepSourceTokens)
            pair.srcToken = collItem;
          map.items.push(pair);
        }
      }
      if (commentEnd && commentEnd < offset)
        onError2(commentEnd, "IMPOSSIBLE", "Map comment with trailing content");
      map.range = [bm.offset, offset, commentEnd ?? offset];
      return map;
    }
    exports2.resolveBlockMap = resolveBlockMap;
  }
});

// ../../node_modules/yaml/dist/compose/resolve-block-seq.js
var require_resolve_block_seq = __commonJS({
  "../../node_modules/yaml/dist/compose/resolve-block-seq.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var YAMLSeq = require_YAMLSeq();
    var resolveProps = require_resolve_props();
    var utilFlowIndentCheck = require_util_flow_indent_check();
    function resolveBlockSeq({ composeNode, composeEmptyNode }, ctx, bs, onError2, tag) {
      const NodeClass = tag?.nodeClass ?? YAMLSeq.YAMLSeq;
      const seq = new NodeClass(ctx.schema);
      if (ctx.atRoot)
        ctx.atRoot = false;
      if (ctx.atKey)
        ctx.atKey = false;
      let offset = bs.offset;
      let commentEnd = null;
      for (const { start, value } of bs.items) {
        const props = resolveProps.resolveProps(start, {
          indicator: "seq-item-ind",
          next: value,
          offset,
          onError: onError2,
          parentIndent: bs.indent,
          startOnNewline: true
        });
        if (!props.found) {
          if (props.anchor || props.tag || value) {
            if (value?.type === "block-seq")
              onError2(props.end, "BAD_INDENT", "All sequence items must start at the same column");
            else
              onError2(offset, "MISSING_CHAR", "Sequence item without - indicator");
          } else {
            commentEnd = props.end;
            if (props.comment)
              seq.comment = props.comment;
            continue;
          }
        }
        const node = value ? composeNode(ctx, value, props, onError2) : composeEmptyNode(ctx, props.end, start, null, props, onError2);
        if (ctx.schema.compat)
          utilFlowIndentCheck.flowIndentCheck(bs.indent, value, onError2);
        offset = node.range[2];
        seq.items.push(node);
      }
      seq.range = [bs.offset, offset, commentEnd ?? offset];
      return seq;
    }
    exports2.resolveBlockSeq = resolveBlockSeq;
  }
});

// ../../node_modules/yaml/dist/compose/resolve-end.js
var require_resolve_end = __commonJS({
  "../../node_modules/yaml/dist/compose/resolve-end.js"(exports2) {
    "use strict";
    init_cjs_shims();
    function resolveEnd(end, offset, reqSpace, onError2) {
      let comment = "";
      if (end) {
        let hasSpace = false;
        let sep3 = "";
        for (const token of end) {
          const { source, type } = token;
          switch (type) {
            case "space":
              hasSpace = true;
              break;
            case "comment": {
              if (reqSpace && !hasSpace)
                onError2(token, "MISSING_CHAR", "Comments must be separated from other tokens by white space characters");
              const cb = source.substring(1) || " ";
              if (!comment)
                comment = cb;
              else
                comment += sep3 + cb;
              sep3 = "";
              break;
            }
            case "newline":
              if (comment)
                sep3 += source;
              hasSpace = true;
              break;
            default:
              onError2(token, "UNEXPECTED_TOKEN", `Unexpected ${type} at node end`);
          }
          offset += source.length;
        }
      }
      return { comment, offset };
    }
    exports2.resolveEnd = resolveEnd;
  }
});

// ../../node_modules/yaml/dist/compose/resolve-flow-collection.js
var require_resolve_flow_collection = __commonJS({
  "../../node_modules/yaml/dist/compose/resolve-flow-collection.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var Pair = require_Pair();
    var YAMLMap = require_YAMLMap();
    var YAMLSeq = require_YAMLSeq();
    var resolveEnd = require_resolve_end();
    var resolveProps = require_resolve_props();
    var utilContainsNewline = require_util_contains_newline();
    var utilMapIncludes = require_util_map_includes();
    var blockMsg = "Block collections are not allowed within flow collections";
    var isBlock = (token) => token && (token.type === "block-map" || token.type === "block-seq");
    function resolveFlowCollection({ composeNode, composeEmptyNode }, ctx, fc, onError2, tag) {
      const isMap = fc.start.source === "{";
      const fcName = isMap ? "flow map" : "flow sequence";
      const NodeClass = tag?.nodeClass ?? (isMap ? YAMLMap.YAMLMap : YAMLSeq.YAMLSeq);
      const coll = new NodeClass(ctx.schema);
      coll.flow = true;
      const atRoot = ctx.atRoot;
      if (atRoot)
        ctx.atRoot = false;
      if (ctx.atKey)
        ctx.atKey = false;
      let offset = fc.offset + fc.start.source.length;
      for (let i = 0; i < fc.items.length; ++i) {
        const collItem = fc.items[i];
        const { start, key, sep: sep3, value } = collItem;
        const props = resolveProps.resolveProps(start, {
          flow: fcName,
          indicator: "explicit-key-ind",
          next: key ?? sep3?.[0],
          offset,
          onError: onError2,
          parentIndent: fc.indent,
          startOnNewline: false
        });
        if (!props.found) {
          if (!props.anchor && !props.tag && !sep3 && !value) {
            if (i === 0 && props.comma)
              onError2(props.comma, "UNEXPECTED_TOKEN", `Unexpected , in ${fcName}`);
            else if (i < fc.items.length - 1)
              onError2(props.start, "UNEXPECTED_TOKEN", `Unexpected empty item in ${fcName}`);
            if (props.comment) {
              if (coll.comment)
                coll.comment += "\n" + props.comment;
              else
                coll.comment = props.comment;
            }
            offset = props.end;
            continue;
          }
          if (!isMap && ctx.options.strict && utilContainsNewline.containsNewline(key))
            onError2(
              key,
              // checked by containsNewline()
              "MULTILINE_IMPLICIT_KEY",
              "Implicit keys of flow sequence pairs need to be on a single line"
            );
        }
        if (i === 0) {
          if (props.comma)
            onError2(props.comma, "UNEXPECTED_TOKEN", `Unexpected , in ${fcName}`);
        } else {
          if (!props.comma)
            onError2(props.start, "MISSING_CHAR", `Missing , between ${fcName} items`);
          if (props.comment) {
            let prevItemComment = "";
            loop: for (const st of start) {
              switch (st.type) {
                case "comma":
                case "space":
                  break;
                case "comment":
                  prevItemComment = st.source.substring(1);
                  break loop;
                default:
                  break loop;
              }
            }
            if (prevItemComment) {
              let prev = coll.items[coll.items.length - 1];
              if (identity.isPair(prev))
                prev = prev.value ?? prev.key;
              if (prev.comment)
                prev.comment += "\n" + prevItemComment;
              else
                prev.comment = prevItemComment;
              props.comment = props.comment.substring(prevItemComment.length + 1);
            }
          }
        }
        if (!isMap && !sep3 && !props.found) {
          const valueNode = value ? composeNode(ctx, value, props, onError2) : composeEmptyNode(ctx, props.end, sep3, null, props, onError2);
          coll.items.push(valueNode);
          offset = valueNode.range[2];
          if (isBlock(value))
            onError2(valueNode.range, "BLOCK_IN_FLOW", blockMsg);
        } else {
          ctx.atKey = true;
          const keyStart = props.end;
          const keyNode = key ? composeNode(ctx, key, props, onError2) : composeEmptyNode(ctx, keyStart, start, null, props, onError2);
          if (isBlock(key))
            onError2(keyNode.range, "BLOCK_IN_FLOW", blockMsg);
          ctx.atKey = false;
          const valueProps = resolveProps.resolveProps(sep3 ?? [], {
            flow: fcName,
            indicator: "map-value-ind",
            next: value,
            offset: keyNode.range[2],
            onError: onError2,
            parentIndent: fc.indent,
            startOnNewline: false
          });
          if (valueProps.found) {
            if (!isMap && !props.found && ctx.options.strict) {
              if (sep3)
                for (const st of sep3) {
                  if (st === valueProps.found)
                    break;
                  if (st.type === "newline") {
                    onError2(st, "MULTILINE_IMPLICIT_KEY", "Implicit keys of flow sequence pairs need to be on a single line");
                    break;
                  }
                }
              if (props.start < valueProps.found.offset - 1024)
                onError2(valueProps.found, "KEY_OVER_1024_CHARS", "The : indicator must be at most 1024 chars after the start of an implicit flow sequence key");
            }
          } else if (value) {
            if ("source" in value && value.source?.[0] === ":")
              onError2(value, "MISSING_CHAR", `Missing space after : in ${fcName}`);
            else
              onError2(valueProps.start, "MISSING_CHAR", `Missing , or : between ${fcName} items`);
          }
          const valueNode = value ? composeNode(ctx, value, valueProps, onError2) : valueProps.found ? composeEmptyNode(ctx, valueProps.end, sep3, null, valueProps, onError2) : null;
          if (valueNode) {
            if (isBlock(value))
              onError2(valueNode.range, "BLOCK_IN_FLOW", blockMsg);
          } else if (valueProps.comment) {
            if (keyNode.comment)
              keyNode.comment += "\n" + valueProps.comment;
            else
              keyNode.comment = valueProps.comment;
          }
          const pair = new Pair.Pair(keyNode, valueNode);
          if (ctx.options.keepSourceTokens)
            pair.srcToken = collItem;
          if (isMap) {
            const map = coll;
            if (utilMapIncludes.mapIncludes(ctx, map.items, keyNode))
              onError2(keyStart, "DUPLICATE_KEY", "Map keys must be unique");
            map.items.push(pair);
          } else {
            const map = new YAMLMap.YAMLMap(ctx.schema);
            map.flow = true;
            map.items.push(pair);
            const endRange = (valueNode ?? keyNode).range;
            map.range = [keyNode.range[0], endRange[1], endRange[2]];
            coll.items.push(map);
          }
          offset = valueNode ? valueNode.range[2] : valueProps.end;
        }
      }
      const expectedEnd = isMap ? "}" : "]";
      const [ce, ...ee] = fc.end;
      let cePos = offset;
      if (ce?.source === expectedEnd)
        cePos = ce.offset + ce.source.length;
      else {
        const name = fcName[0].toUpperCase() + fcName.substring(1);
        const msg = atRoot ? `${name} must end with a ${expectedEnd}` : `${name} in block collection must be sufficiently indented and end with a ${expectedEnd}`;
        onError2(offset, atRoot ? "MISSING_CHAR" : "BAD_INDENT", msg);
        if (ce && ce.source.length !== 1)
          ee.unshift(ce);
      }
      if (ee.length > 0) {
        const end = resolveEnd.resolveEnd(ee, cePos, ctx.options.strict, onError2);
        if (end.comment) {
          if (coll.comment)
            coll.comment += "\n" + end.comment;
          else
            coll.comment = end.comment;
        }
        coll.range = [fc.offset, cePos, end.offset];
      } else {
        coll.range = [fc.offset, cePos, cePos];
      }
      return coll;
    }
    exports2.resolveFlowCollection = resolveFlowCollection;
  }
});

// ../../node_modules/yaml/dist/compose/compose-collection.js
var require_compose_collection = __commonJS({
  "../../node_modules/yaml/dist/compose/compose-collection.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var Scalar = require_Scalar();
    var YAMLMap = require_YAMLMap();
    var YAMLSeq = require_YAMLSeq();
    var resolveBlockMap = require_resolve_block_map();
    var resolveBlockSeq = require_resolve_block_seq();
    var resolveFlowCollection = require_resolve_flow_collection();
    function resolveCollection(CN, ctx, token, onError2, tagName, tag) {
      const coll = token.type === "block-map" ? resolveBlockMap.resolveBlockMap(CN, ctx, token, onError2, tag) : token.type === "block-seq" ? resolveBlockSeq.resolveBlockSeq(CN, ctx, token, onError2, tag) : resolveFlowCollection.resolveFlowCollection(CN, ctx, token, onError2, tag);
      const Coll = coll.constructor;
      if (tagName === "!" || tagName === Coll.tagName) {
        coll.tag = Coll.tagName;
        return coll;
      }
      if (tagName)
        coll.tag = tagName;
      return coll;
    }
    function composeCollection(CN, ctx, token, props, onError2) {
      const tagToken = props.tag;
      const tagName = !tagToken ? null : ctx.directives.tagName(tagToken.source, (msg) => onError2(tagToken, "TAG_RESOLVE_FAILED", msg));
      if (token.type === "block-seq") {
        const { anchor, newlineAfterProp: nl } = props;
        const lastProp = anchor && tagToken ? anchor.offset > tagToken.offset ? anchor : tagToken : anchor ?? tagToken;
        if (lastProp && (!nl || nl.offset < lastProp.offset)) {
          const message = "Missing newline after block sequence props";
          onError2(lastProp, "MISSING_CHAR", message);
        }
      }
      const expType = token.type === "block-map" ? "map" : token.type === "block-seq" ? "seq" : token.start.source === "{" ? "map" : "seq";
      if (!tagToken || !tagName || tagName === "!" || tagName === YAMLMap.YAMLMap.tagName && expType === "map" || tagName === YAMLSeq.YAMLSeq.tagName && expType === "seq") {
        return resolveCollection(CN, ctx, token, onError2, tagName);
      }
      let tag = ctx.schema.tags.find((t) => t.tag === tagName && t.collection === expType);
      if (!tag) {
        const kt = ctx.schema.knownTags[tagName];
        if (kt?.collection === expType) {
          ctx.schema.tags.push(Object.assign({}, kt, { default: false }));
          tag = kt;
        } else {
          if (kt) {
            onError2(tagToken, "BAD_COLLECTION_TYPE", `${kt.tag} used for ${expType} collection, but expects ${kt.collection ?? "scalar"}`, true);
          } else {
            onError2(tagToken, "TAG_RESOLVE_FAILED", `Unresolved tag: ${tagName}`, true);
          }
          return resolveCollection(CN, ctx, token, onError2, tagName);
        }
      }
      const coll = resolveCollection(CN, ctx, token, onError2, tagName, tag);
      const res = tag.resolve?.(coll, (msg) => onError2(tagToken, "TAG_RESOLVE_FAILED", msg), ctx.options) ?? coll;
      const node = identity.isNode(res) ? res : new Scalar.Scalar(res);
      node.range = coll.range;
      node.tag = tagName;
      if (tag?.format)
        node.format = tag.format;
      return node;
    }
    exports2.composeCollection = composeCollection;
  }
});

// ../../node_modules/yaml/dist/compose/resolve-block-scalar.js
var require_resolve_block_scalar = __commonJS({
  "../../node_modules/yaml/dist/compose/resolve-block-scalar.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var Scalar = require_Scalar();
    function resolveBlockScalar(ctx, scalar, onError2) {
      const start = scalar.offset;
      const header = parseBlockScalarHeader(scalar, ctx.options.strict, onError2);
      if (!header)
        return { value: "", type: null, comment: "", range: [start, start, start] };
      const type = header.mode === ">" ? Scalar.Scalar.BLOCK_FOLDED : Scalar.Scalar.BLOCK_LITERAL;
      const lines = scalar.source ? splitLines(scalar.source) : [];
      let chompStart = lines.length;
      for (let i = lines.length - 1; i >= 0; --i) {
        const content = lines[i][1];
        if (content === "" || content === "\r")
          chompStart = i;
        else
          break;
      }
      if (chompStart === 0) {
        const value2 = header.chomp === "+" && lines.length > 0 ? "\n".repeat(Math.max(1, lines.length - 1)) : "";
        let end2 = start + header.length;
        if (scalar.source)
          end2 += scalar.source.length;
        return { value: value2, type, comment: header.comment, range: [start, end2, end2] };
      }
      let trimIndent = scalar.indent + header.indent;
      let offset = scalar.offset + header.length;
      let contentStart = 0;
      for (let i = 0; i < chompStart; ++i) {
        const [indent, content] = lines[i];
        if (content === "" || content === "\r") {
          if (header.indent === 0 && indent.length > trimIndent)
            trimIndent = indent.length;
        } else {
          if (indent.length < trimIndent) {
            const message = "Block scalars with more-indented leading empty lines must use an explicit indentation indicator";
            onError2(offset + indent.length, "MISSING_CHAR", message);
          }
          if (header.indent === 0)
            trimIndent = indent.length;
          contentStart = i;
          if (trimIndent === 0 && !ctx.atRoot) {
            const message = "Block scalar values in collections must be indented";
            onError2(offset, "BAD_INDENT", message);
          }
          break;
        }
        offset += indent.length + content.length + 1;
      }
      for (let i = lines.length - 1; i >= chompStart; --i) {
        if (lines[i][0].length > trimIndent)
          chompStart = i + 1;
      }
      let value = "";
      let sep3 = "";
      let prevMoreIndented = false;
      for (let i = 0; i < contentStart; ++i)
        value += lines[i][0].slice(trimIndent) + "\n";
      for (let i = contentStart; i < chompStart; ++i) {
        let [indent, content] = lines[i];
        offset += indent.length + content.length + 1;
        const crlf = content[content.length - 1] === "\r";
        if (crlf)
          content = content.slice(0, -1);
        if (content && indent.length < trimIndent) {
          const src = header.indent ? "explicit indentation indicator" : "first line";
          const message = `Block scalar lines must not be less indented than their ${src}`;
          onError2(offset - content.length - (crlf ? 2 : 1), "BAD_INDENT", message);
          indent = "";
        }
        if (type === Scalar.Scalar.BLOCK_LITERAL) {
          value += sep3 + indent.slice(trimIndent) + content;
          sep3 = "\n";
        } else if (indent.length > trimIndent || content[0] === "	") {
          if (sep3 === " ")
            sep3 = "\n";
          else if (!prevMoreIndented && sep3 === "\n")
            sep3 = "\n\n";
          value += sep3 + indent.slice(trimIndent) + content;
          sep3 = "\n";
          prevMoreIndented = true;
        } else if (content === "") {
          if (sep3 === "\n")
            value += "\n";
          else
            sep3 = "\n";
        } else {
          value += sep3 + content;
          sep3 = " ";
          prevMoreIndented = false;
        }
      }
      switch (header.chomp) {
        case "-":
          break;
        case "+":
          for (let i = chompStart; i < lines.length; ++i)
            value += "\n" + lines[i][0].slice(trimIndent);
          if (value[value.length - 1] !== "\n")
            value += "\n";
          break;
        default:
          value += "\n";
      }
      const end = start + header.length + scalar.source.length;
      return { value, type, comment: header.comment, range: [start, end, end] };
    }
    function parseBlockScalarHeader({ offset, props }, strict, onError2) {
      if (props[0].type !== "block-scalar-header") {
        onError2(props[0], "IMPOSSIBLE", "Block scalar header not found");
        return null;
      }
      const { source } = props[0];
      const mode = source[0];
      let indent = 0;
      let chomp = "";
      let error = -1;
      for (let i = 1; i < source.length; ++i) {
        const ch = source[i];
        if (!chomp && (ch === "-" || ch === "+"))
          chomp = ch;
        else {
          const n = Number(ch);
          if (!indent && n)
            indent = n;
          else if (error === -1)
            error = offset + i;
        }
      }
      if (error !== -1)
        onError2(error, "UNEXPECTED_TOKEN", `Block scalar header includes extra characters: ${source}`);
      let hasSpace = false;
      let comment = "";
      let length = source.length;
      for (let i = 1; i < props.length; ++i) {
        const token = props[i];
        switch (token.type) {
          case "space":
            hasSpace = true;
          // fallthrough
          case "newline":
            length += token.source.length;
            break;
          case "comment":
            if (strict && !hasSpace) {
              const message = "Comments must be separated from other tokens by white space characters";
              onError2(token, "MISSING_CHAR", message);
            }
            length += token.source.length;
            comment = token.source.substring(1);
            break;
          case "error":
            onError2(token, "UNEXPECTED_TOKEN", token.message);
            length += token.source.length;
            break;
          /* istanbul ignore next should not happen */
          default: {
            const message = `Unexpected token in block scalar header: ${token.type}`;
            onError2(token, "UNEXPECTED_TOKEN", message);
            const ts = token.source;
            if (ts && typeof ts === "string")
              length += ts.length;
          }
        }
      }
      return { mode, indent, chomp, comment, length };
    }
    function splitLines(source) {
      const split = source.split(/\n( *)/);
      const first = split[0];
      const m = first.match(/^( *)/);
      const line0 = m?.[1] ? [m[1], first.slice(m[1].length)] : ["", first];
      const lines = [line0];
      for (let i = 1; i < split.length; i += 2)
        lines.push([split[i], split[i + 1]]);
      return lines;
    }
    exports2.resolveBlockScalar = resolveBlockScalar;
  }
});

// ../../node_modules/yaml/dist/compose/resolve-flow-scalar.js
var require_resolve_flow_scalar = __commonJS({
  "../../node_modules/yaml/dist/compose/resolve-flow-scalar.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var Scalar = require_Scalar();
    var resolveEnd = require_resolve_end();
    function resolveFlowScalar(scalar, strict, onError2) {
      const { offset, type, source, end } = scalar;
      let _type;
      let value;
      const _onError = (rel, code, msg) => onError2(offset + rel, code, msg);
      switch (type) {
        case "scalar":
          _type = Scalar.Scalar.PLAIN;
          value = plainValue(source, _onError);
          break;
        case "single-quoted-scalar":
          _type = Scalar.Scalar.QUOTE_SINGLE;
          value = singleQuotedValue(source, _onError);
          break;
        case "double-quoted-scalar":
          _type = Scalar.Scalar.QUOTE_DOUBLE;
          value = doubleQuotedValue(source, _onError);
          break;
        /* istanbul ignore next should not happen */
        default:
          onError2(scalar, "UNEXPECTED_TOKEN", `Expected a flow scalar value, but found: ${type}`);
          return {
            value: "",
            type: null,
            comment: "",
            range: [offset, offset + source.length, offset + source.length]
          };
      }
      const valueEnd = offset + source.length;
      const re = resolveEnd.resolveEnd(end, valueEnd, strict, onError2);
      return {
        value,
        type: _type,
        comment: re.comment,
        range: [offset, valueEnd, re.offset]
      };
    }
    function plainValue(source, onError2) {
      let badChar = "";
      switch (source[0]) {
        /* istanbul ignore next should not happen */
        case "	":
          badChar = "a tab character";
          break;
        case ",":
          badChar = "flow indicator character ,";
          break;
        case "%":
          badChar = "directive indicator character %";
          break;
        case "|":
        case ">": {
          badChar = `block scalar indicator ${source[0]}`;
          break;
        }
        case "@":
        case "`": {
          badChar = `reserved character ${source[0]}`;
          break;
        }
      }
      if (badChar)
        onError2(0, "BAD_SCALAR_START", `Plain value cannot start with ${badChar}`);
      return unfoldLines(source);
    }
    function singleQuotedValue(source, onError2) {
      if (source[source.length - 1] !== "'" || source.length === 1)
        onError2(source.length, "MISSING_CHAR", "Missing closing 'quote");
      return unfoldLines(source.slice(1, -1)).replace(/''/g, "'");
    }
    function unfoldLines(source) {
      const line = /(.*?)\r?\n/sy;
      let match = line.exec(source);
      if (!match)
        return source;
      let trimEnd, trimBoth;
      try {
        trimEnd = new RegExp("(?<![ 	])[ 	]+$");
        trimBoth = new RegExp("^[ 	]+|(?<![ 	])[ 	]+$", "g");
      } catch {
        trimEnd = /[ \t]+$/;
        trimBoth = /^[ \t]+|[ \t]+$/g;
      }
      let res = match[1].replace(trimEnd, "");
      let sep3 = " ";
      let pos = line.lastIndex;
      while (match = line.exec(source)) {
        const lm = match[1].replace(trimBoth, "");
        if (lm === "") {
          if (sep3 === "\n")
            res += sep3;
          else
            sep3 = "\n";
        } else {
          res += sep3 + lm;
          sep3 = " ";
        }
        pos = line.lastIndex;
      }
      const last = /[ \t]*(.*)/sy;
      last.lastIndex = pos;
      match = last.exec(source);
      return res + sep3 + (match?.[1] ?? "");
    }
    function doubleQuotedValue(source, onError2) {
      let res = "";
      for (let i = 1; i < source.length - 1; ++i) {
        const ch = source[i];
        if (ch === "\r" && source[i + 1] === "\n")
          continue;
        if (ch === "\n") {
          const { fold, offset } = foldNewline(source, i);
          res += fold;
          i = offset;
        } else if (ch === "\\") {
          let next = source[++i];
          const cc = escapeCodes[next];
          if (cc)
            res += cc;
          else if (next === "\n") {
            next = source[i + 1];
            while (next === " " || next === "	")
              next = source[++i + 1];
          } else if (next === "\r" && source[i + 1] === "\n") {
            next = source[++i + 1];
            while (next === " " || next === "	")
              next = source[++i + 1];
          } else if (next === "x" || next === "u" || next === "U") {
            const length = next === "x" ? 2 : next === "u" ? 4 : 8;
            res += parseCharCode(source, i + 1, length, onError2);
            i += length;
          } else {
            const raw = source.substr(i - 1, 2);
            onError2(i - 1, "BAD_DQ_ESCAPE", `Invalid escape sequence ${raw}`);
            res += raw;
          }
        } else if (ch === " " || ch === "	") {
          const wsStart = i;
          let next = source[i + 1];
          while (next === " " || next === "	")
            next = source[++i + 1];
          if (next !== "\n" && !(next === "\r" && source[i + 2] === "\n"))
            res += i > wsStart ? source.slice(wsStart, i + 1) : ch;
        } else {
          res += ch;
        }
      }
      if (source[source.length - 1] !== '"' || source.length === 1)
        onError2(source.length, "MISSING_CHAR", 'Missing closing "quote');
      return res;
    }
    function foldNewline(source, offset) {
      let fold = "";
      let ch = source[offset + 1];
      while (ch === " " || ch === "	" || ch === "\n" || ch === "\r") {
        if (ch === "\r" && source[offset + 2] !== "\n")
          break;
        if (ch === "\n")
          fold += "\n";
        offset += 1;
        ch = source[offset + 1];
      }
      if (!fold)
        fold = " ";
      return { fold, offset };
    }
    var escapeCodes = {
      "0": "\0",
      // null character
      a: "\x07",
      // bell character
      b: "\b",
      // backspace
      e: "\x1B",
      // escape character
      f: "\f",
      // form feed
      n: "\n",
      // line feed
      r: "\r",
      // carriage return
      t: "	",
      // horizontal tab
      v: "\v",
      // vertical tab
      N: "\x85",
      // Unicode next line
      _: "\xA0",
      // Unicode non-breaking space
      L: "\u2028",
      // Unicode line separator
      P: "\u2029",
      // Unicode paragraph separator
      " ": " ",
      '"': '"',
      "/": "/",
      "\\": "\\",
      "	": "	"
    };
    function parseCharCode(source, offset, length, onError2) {
      const cc = source.substr(offset, length);
      const ok = cc.length === length && /^[0-9a-fA-F]+$/.test(cc);
      const code = ok ? parseInt(cc, 16) : NaN;
      try {
        return String.fromCodePoint(code);
      } catch {
        const raw = source.substr(offset - 2, length + 2);
        onError2(offset - 2, "BAD_DQ_ESCAPE", `Invalid escape sequence ${raw}`);
        return raw;
      }
    }
    exports2.resolveFlowScalar = resolveFlowScalar;
  }
});

// ../../node_modules/yaml/dist/compose/compose-scalar.js
var require_compose_scalar = __commonJS({
  "../../node_modules/yaml/dist/compose/compose-scalar.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var identity = require_identity();
    var Scalar = require_Scalar();
    var resolveBlockScalar = require_resolve_block_scalar();
    var resolveFlowScalar = require_resolve_flow_scalar();
    function composeScalar(ctx, token, tagToken, onError2) {
      const { value, type, comment, range } = token.type === "block-scalar" ? resolveBlockScalar.resolveBlockScalar(ctx, token, onError2) : resolveFlowScalar.resolveFlowScalar(token, ctx.options.strict, onError2);
      const tagName = tagToken ? ctx.directives.tagName(tagToken.source, (msg) => onError2(tagToken, "TAG_RESOLVE_FAILED", msg)) : null;
      let tag;
      if (ctx.options.stringKeys && ctx.atKey) {
        tag = ctx.schema[identity.SCALAR];
      } else if (tagName)
        tag = findScalarTagByName(ctx.schema, value, tagName, tagToken, onError2);
      else if (token.type === "scalar")
        tag = findScalarTagByTest(ctx, value, token, onError2);
      else
        tag = ctx.schema[identity.SCALAR];
      let scalar;
      try {
        const res = tag.resolve(value, (msg) => onError2(tagToken ?? token, "TAG_RESOLVE_FAILED", msg), ctx.options);
        scalar = identity.isScalar(res) ? res : new Scalar.Scalar(res);
      } catch (error) {
        const msg = error instanceof Error ? error.message : String(error);
        onError2(tagToken ?? token, "TAG_RESOLVE_FAILED", msg);
        scalar = new Scalar.Scalar(value);
      }
      scalar.range = range;
      scalar.source = value;
      if (type)
        scalar.type = type;
      if (tagName)
        scalar.tag = tagName;
      if (tag.format)
        scalar.format = tag.format;
      if (comment)
        scalar.comment = comment;
      return scalar;
    }
    function findScalarTagByName(schema, value, tagName, tagToken, onError2) {
      if (tagName === "!")
        return schema[identity.SCALAR];
      const matchWithTest = [];
      for (const tag of schema.tags) {
        if (!tag.collection && tag.tag === tagName) {
          if (tag.default && tag.test)
            matchWithTest.push(tag);
          else
            return tag;
        }
      }
      for (const tag of matchWithTest)
        if (tag.test?.test(value))
          return tag;
      const kt = schema.knownTags[tagName];
      if (kt && !kt.collection) {
        schema.tags.push(Object.assign({}, kt, { default: false, test: void 0 }));
        return kt;
      }
      onError2(tagToken, "TAG_RESOLVE_FAILED", `Unresolved tag: ${tagName}`, tagName !== "tag:yaml.org,2002:str");
      return schema[identity.SCALAR];
    }
    function findScalarTagByTest({ atKey, directives, schema }, value, token, onError2) {
      const tag = schema.tags.find((tag2) => (tag2.default === true || atKey && tag2.default === "key") && tag2.test?.test(value)) || schema[identity.SCALAR];
      if (schema.compat) {
        const compat = schema.compat.find((tag2) => tag2.default && tag2.test?.test(value)) ?? schema[identity.SCALAR];
        if (tag.tag !== compat.tag) {
          const ts = directives.tagString(tag.tag);
          const cs = directives.tagString(compat.tag);
          const msg = `Value may be parsed as either ${ts} or ${cs}`;
          onError2(token, "TAG_RESOLVE_FAILED", msg, true);
        }
      }
      return tag;
    }
    exports2.composeScalar = composeScalar;
  }
});

// ../../node_modules/yaml/dist/compose/util-empty-scalar-position.js
var require_util_empty_scalar_position = __commonJS({
  "../../node_modules/yaml/dist/compose/util-empty-scalar-position.js"(exports2) {
    "use strict";
    init_cjs_shims();
    function emptyScalarPosition(offset, before, pos) {
      if (before) {
        pos ?? (pos = before.length);
        for (let i = pos - 1; i >= 0; --i) {
          let st = before[i];
          switch (st.type) {
            case "space":
            case "comment":
            case "newline":
              offset -= st.source.length;
              continue;
          }
          st = before[++i];
          while (st?.type === "space") {
            offset += st.source.length;
            st = before[++i];
          }
          break;
        }
      }
      return offset;
    }
    exports2.emptyScalarPosition = emptyScalarPosition;
  }
});

// ../../node_modules/yaml/dist/compose/compose-node.js
var require_compose_node = __commonJS({
  "../../node_modules/yaml/dist/compose/compose-node.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var Alias = require_Alias();
    var identity = require_identity();
    var composeCollection = require_compose_collection();
    var composeScalar = require_compose_scalar();
    var resolveEnd = require_resolve_end();
    var utilEmptyScalarPosition = require_util_empty_scalar_position();
    var CN = { composeNode, composeEmptyNode };
    function composeNode(ctx, token, props, onError2) {
      const atKey = ctx.atKey;
      const { spaceBefore, comment, anchor, tag } = props;
      let node;
      let isSrcToken = true;
      switch (token.type) {
        case "alias":
          node = composeAlias(ctx, token, onError2);
          if (anchor || tag)
            onError2(token, "ALIAS_PROPS", "An alias node must not specify any properties");
          break;
        case "scalar":
        case "single-quoted-scalar":
        case "double-quoted-scalar":
        case "block-scalar":
          node = composeScalar.composeScalar(ctx, token, tag, onError2);
          if (anchor)
            node.anchor = anchor.source.substring(1);
          break;
        case "block-map":
        case "block-seq":
        case "flow-collection":
          try {
            node = composeCollection.composeCollection(CN, ctx, token, props, onError2);
            if (anchor)
              node.anchor = anchor.source.substring(1);
          } catch (error) {
            const message = error instanceof Error ? error.message : String(error);
            onError2(token, "RESOURCE_EXHAUSTION", message);
          }
          break;
        default: {
          const message = token.type === "error" ? token.message : `Unsupported token (type: ${token.type})`;
          onError2(token, "UNEXPECTED_TOKEN", message);
          isSrcToken = false;
        }
      }
      node ?? (node = composeEmptyNode(ctx, token.offset, void 0, null, props, onError2));
      if (anchor && node.anchor === "")
        onError2(anchor, "BAD_ALIAS", "Anchor cannot be an empty string");
      if (atKey && ctx.options.stringKeys && (!identity.isScalar(node) || typeof node.value !== "string" || node.tag && node.tag !== "tag:yaml.org,2002:str")) {
        const msg = "With stringKeys, all keys must be strings";
        onError2(tag ?? token, "NON_STRING_KEY", msg);
      }
      if (spaceBefore)
        node.spaceBefore = true;
      if (comment) {
        if (token.type === "scalar" && token.source === "")
          node.comment = comment;
        else
          node.commentBefore = comment;
      }
      if (ctx.options.keepSourceTokens && isSrcToken)
        node.srcToken = token;
      return node;
    }
    function composeEmptyNode(ctx, offset, before, pos, { spaceBefore, comment, anchor, tag, end }, onError2) {
      const token = {
        type: "scalar",
        offset: utilEmptyScalarPosition.emptyScalarPosition(offset, before, pos),
        indent: -1,
        source: ""
      };
      const node = composeScalar.composeScalar(ctx, token, tag, onError2);
      if (anchor) {
        node.anchor = anchor.source.substring(1);
        if (node.anchor === "")
          onError2(anchor, "BAD_ALIAS", "Anchor cannot be an empty string");
      }
      if (spaceBefore)
        node.spaceBefore = true;
      if (comment) {
        node.comment = comment;
        node.range[2] = end;
      }
      return node;
    }
    function composeAlias({ options }, { offset, source, end }, onError2) {
      const alias = new Alias.Alias(source.substring(1));
      if (alias.source === "")
        onError2(offset, "BAD_ALIAS", "Alias cannot be an empty string");
      if (alias.source.endsWith(":"))
        onError2(offset + source.length - 1, "BAD_ALIAS", "Alias ending in : is ambiguous", true);
      const valueEnd = offset + source.length;
      const re = resolveEnd.resolveEnd(end, valueEnd, options.strict, onError2);
      alias.range = [offset, valueEnd, re.offset];
      if (re.comment)
        alias.comment = re.comment;
      return alias;
    }
    exports2.composeEmptyNode = composeEmptyNode;
    exports2.composeNode = composeNode;
  }
});

// ../../node_modules/yaml/dist/compose/compose-doc.js
var require_compose_doc = __commonJS({
  "../../node_modules/yaml/dist/compose/compose-doc.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var Document = require_Document();
    var composeNode = require_compose_node();
    var resolveEnd = require_resolve_end();
    var resolveProps = require_resolve_props();
    function composeDoc(options, directives, { offset, start, value, end }, onError2) {
      const opts = Object.assign({ _directives: directives }, options);
      const doc = new Document.Document(void 0, opts);
      const ctx = {
        atKey: false,
        atRoot: true,
        directives: doc.directives,
        options: doc.options,
        schema: doc.schema
      };
      const props = resolveProps.resolveProps(start, {
        indicator: "doc-start",
        next: value ?? end?.[0],
        offset,
        onError: onError2,
        parentIndent: 0,
        startOnNewline: true
      });
      if (props.found) {
        doc.directives.docStart = true;
        if (value && (value.type === "block-map" || value.type === "block-seq") && !props.hasNewline)
          onError2(props.end, "MISSING_CHAR", "Block collection cannot start on same line with directives-end marker");
      }
      doc.contents = value ? composeNode.composeNode(ctx, value, props, onError2) : composeNode.composeEmptyNode(ctx, props.end, start, null, props, onError2);
      const contentEnd = doc.contents.range[2];
      const re = resolveEnd.resolveEnd(end, contentEnd, false, onError2);
      if (re.comment)
        doc.comment = re.comment;
      doc.range = [offset, contentEnd, re.offset];
      return doc;
    }
    exports2.composeDoc = composeDoc;
  }
});

// ../../node_modules/yaml/dist/compose/composer.js
var require_composer = __commonJS({
  "../../node_modules/yaml/dist/compose/composer.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var node_process = require("process");
    var directives = require_directives();
    var Document = require_Document();
    var errors = require_errors();
    var identity = require_identity();
    var composeDoc = require_compose_doc();
    var resolveEnd = require_resolve_end();
    function getErrorPos(src) {
      if (typeof src === "number")
        return [src, src + 1];
      if (Array.isArray(src))
        return src.length === 2 ? src : [src[0], src[1]];
      const { offset, source } = src;
      return [offset, offset + (typeof source === "string" ? source.length : 1)];
    }
    function parsePrelude(prelude) {
      let comment = "";
      let atComment = false;
      let afterEmptyLine = false;
      for (let i = 0; i < prelude.length; ++i) {
        const source = prelude[i];
        switch (source[0]) {
          case "#":
            comment += (comment === "" ? "" : afterEmptyLine ? "\n\n" : "\n") + (source.substring(1) || " ");
            atComment = true;
            afterEmptyLine = false;
            break;
          case "%":
            if (prelude[i + 1]?.[0] !== "#")
              i += 1;
            atComment = false;
            break;
          default:
            if (!atComment)
              afterEmptyLine = true;
            atComment = false;
        }
      }
      return { comment, afterEmptyLine };
    }
    var Composer = class {
      constructor(options = {}) {
        this.doc = null;
        this.atDirectives = false;
        this.prelude = [];
        this.errors = [];
        this.warnings = [];
        this.onError = (source, code, message, warning) => {
          const pos = getErrorPos(source);
          if (warning)
            this.warnings.push(new errors.YAMLWarning(pos, code, message));
          else
            this.errors.push(new errors.YAMLParseError(pos, code, message));
        };
        this.directives = new directives.Directives({ version: options.version || "1.2" });
        this.options = options;
      }
      decorate(doc, afterDoc) {
        const { comment, afterEmptyLine } = parsePrelude(this.prelude);
        if (comment) {
          const dc = doc.contents;
          if (afterDoc) {
            doc.comment = doc.comment ? `${doc.comment}
${comment}` : comment;
          } else if (afterEmptyLine || doc.directives.docStart || !dc) {
            doc.commentBefore = comment;
          } else if (identity.isCollection(dc) && !dc.flow && dc.items.length > 0) {
            let it = dc.items[0];
            if (identity.isPair(it))
              it = it.key;
            const cb = it.commentBefore;
            it.commentBefore = cb ? `${comment}
${cb}` : comment;
          } else {
            const cb = dc.commentBefore;
            dc.commentBefore = cb ? `${comment}
${cb}` : comment;
          }
        }
        if (afterDoc) {
          for (let i = 0; i < this.errors.length; ++i)
            doc.errors.push(this.errors[i]);
          for (let i = 0; i < this.warnings.length; ++i)
            doc.warnings.push(this.warnings[i]);
        } else {
          doc.errors = this.errors;
          doc.warnings = this.warnings;
        }
        this.prelude = [];
        this.errors = [];
        this.warnings = [];
      }
      /**
       * Current stream status information.
       *
       * Mostly useful at the end of input for an empty stream.
       */
      streamInfo() {
        return {
          comment: parsePrelude(this.prelude).comment,
          directives: this.directives,
          errors: this.errors,
          warnings: this.warnings
        };
      }
      /**
       * Compose tokens into documents.
       *
       * @param forceDoc - If the stream contains no document, still emit a final document including any comments and directives that would be applied to a subsequent document.
       * @param endOffset - Should be set if `forceDoc` is also set, to set the document range end and to indicate errors correctly.
       */
      *compose(tokens, forceDoc = false, endOffset = -1) {
        for (const token of tokens)
          yield* this.next(token);
        yield* this.end(forceDoc, endOffset);
      }
      /** Advance the composer by one CST token. */
      *next(token) {
        if (node_process.env.LOG_STREAM)
          console.dir(token, { depth: null });
        switch (token.type) {
          case "directive":
            this.directives.add(token.source, (offset, message, warning) => {
              const pos = getErrorPos(token);
              pos[0] += offset;
              this.onError(pos, "BAD_DIRECTIVE", message, warning);
            });
            this.prelude.push(token.source);
            this.atDirectives = true;
            break;
          case "document": {
            const doc = composeDoc.composeDoc(this.options, this.directives, token, this.onError);
            if (this.atDirectives && !doc.directives.docStart)
              this.onError(token, "MISSING_CHAR", "Missing directives-end/doc-start indicator line");
            this.decorate(doc, false);
            if (this.doc)
              yield this.doc;
            this.doc = doc;
            this.atDirectives = false;
            break;
          }
          case "byte-order-mark":
          case "space":
            break;
          case "comment":
          case "newline":
            this.prelude.push(token.source);
            break;
          case "error": {
            const msg = token.source ? `${token.message}: ${JSON.stringify(token.source)}` : token.message;
            const error = new errors.YAMLParseError(getErrorPos(token), "UNEXPECTED_TOKEN", msg);
            if (this.atDirectives || !this.doc)
              this.errors.push(error);
            else
              this.doc.errors.push(error);
            break;
          }
          case "doc-end": {
            if (!this.doc) {
              const msg = "Unexpected doc-end without preceding document";
              this.errors.push(new errors.YAMLParseError(getErrorPos(token), "UNEXPECTED_TOKEN", msg));
              break;
            }
            this.doc.directives.docEnd = true;
            const end = resolveEnd.resolveEnd(token.end, token.offset + token.source.length, this.doc.options.strict, this.onError);
            this.decorate(this.doc, true);
            if (end.comment) {
              const dc = this.doc.comment;
              this.doc.comment = dc ? `${dc}
${end.comment}` : end.comment;
            }
            this.doc.range[2] = end.offset;
            break;
          }
          default:
            this.errors.push(new errors.YAMLParseError(getErrorPos(token), "UNEXPECTED_TOKEN", `Unsupported token ${token.type}`));
        }
      }
      /**
       * Call at end of input to yield any remaining document.
       *
       * @param forceDoc - If the stream contains no document, still emit a final document including any comments and directives that would be applied to a subsequent document.
       * @param endOffset - Should be set if `forceDoc` is also set, to set the document range end and to indicate errors correctly.
       */
      *end(forceDoc = false, endOffset = -1) {
        if (this.doc) {
          this.decorate(this.doc, true);
          yield this.doc;
          this.doc = null;
        } else if (forceDoc) {
          const opts = Object.assign({ _directives: this.directives }, this.options);
          const doc = new Document.Document(void 0, opts);
          if (this.atDirectives)
            this.onError(endOffset, "MISSING_CHAR", "Missing directives-end indicator line");
          doc.range = [0, endOffset, endOffset];
          this.decorate(doc, false);
          yield doc;
        }
      }
    };
    exports2.Composer = Composer;
  }
});

// ../../node_modules/yaml/dist/parse/cst-scalar.js
var require_cst_scalar = __commonJS({
  "../../node_modules/yaml/dist/parse/cst-scalar.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var resolveBlockScalar = require_resolve_block_scalar();
    var resolveFlowScalar = require_resolve_flow_scalar();
    var errors = require_errors();
    var stringifyString = require_stringifyString();
    function resolveAsScalar(token, strict = true, onError2) {
      if (token) {
        const _onError = (pos, code, message) => {
          const offset = typeof pos === "number" ? pos : Array.isArray(pos) ? pos[0] : pos.offset;
          if (onError2)
            onError2(offset, code, message);
          else
            throw new errors.YAMLParseError([offset, offset + 1], code, message);
        };
        switch (token.type) {
          case "scalar":
          case "single-quoted-scalar":
          case "double-quoted-scalar":
            return resolveFlowScalar.resolveFlowScalar(token, strict, _onError);
          case "block-scalar":
            return resolveBlockScalar.resolveBlockScalar({ options: { strict } }, token, _onError);
        }
      }
      return null;
    }
    function createScalarToken(value, context) {
      const { implicitKey = false, indent, inFlow = false, offset = -1, type = "PLAIN" } = context;
      const source = stringifyString.stringifyString({ type, value }, {
        implicitKey,
        indent: indent > 0 ? " ".repeat(indent) : "",
        inFlow,
        options: { blockQuote: true, lineWidth: -1 }
      });
      const end = context.end ?? [
        { type: "newline", offset: -1, indent, source: "\n" }
      ];
      switch (source[0]) {
        case "|":
        case ">": {
          const he = source.indexOf("\n");
          const head = source.substring(0, he);
          const body = source.substring(he + 1) + "\n";
          const props = [
            { type: "block-scalar-header", offset, indent, source: head }
          ];
          if (!addEndtoBlockProps(props, end))
            props.push({ type: "newline", offset: -1, indent, source: "\n" });
          return { type: "block-scalar", offset, indent, props, source: body };
        }
        case '"':
          return { type: "double-quoted-scalar", offset, indent, source, end };
        case "'":
          return { type: "single-quoted-scalar", offset, indent, source, end };
        default:
          return { type: "scalar", offset, indent, source, end };
      }
    }
    function setScalarValue(token, value, context = {}) {
      let { afterKey = false, implicitKey = false, inFlow = false, type } = context;
      let indent = "indent" in token ? token.indent : null;
      if (afterKey && typeof indent === "number")
        indent += 2;
      if (!type)
        switch (token.type) {
          case "single-quoted-scalar":
            type = "QUOTE_SINGLE";
            break;
          case "double-quoted-scalar":
            type = "QUOTE_DOUBLE";
            break;
          case "block-scalar": {
            const header = token.props[0];
            if (header.type !== "block-scalar-header")
              throw new Error("Invalid block scalar header");
            type = header.source[0] === ">" ? "BLOCK_FOLDED" : "BLOCK_LITERAL";
            break;
          }
          default:
            type = "PLAIN";
        }
      const source = stringifyString.stringifyString({ type, value }, {
        implicitKey: implicitKey || indent === null,
        indent: indent !== null && indent > 0 ? " ".repeat(indent) : "",
        inFlow,
        options: { blockQuote: true, lineWidth: -1 }
      });
      switch (source[0]) {
        case "|":
        case ">":
          setBlockScalarValue(token, source);
          break;
        case '"':
          setFlowScalarValue(token, source, "double-quoted-scalar");
          break;
        case "'":
          setFlowScalarValue(token, source, "single-quoted-scalar");
          break;
        default:
          setFlowScalarValue(token, source, "scalar");
      }
    }
    function setBlockScalarValue(token, source) {
      const he = source.indexOf("\n");
      const head = source.substring(0, he);
      const body = source.substring(he + 1) + "\n";
      if (token.type === "block-scalar") {
        const header = token.props[0];
        if (header.type !== "block-scalar-header")
          throw new Error("Invalid block scalar header");
        header.source = head;
        token.source = body;
      } else {
        const { offset } = token;
        const indent = "indent" in token ? token.indent : -1;
        const props = [
          { type: "block-scalar-header", offset, indent, source: head }
        ];
        if (!addEndtoBlockProps(props, "end" in token ? token.end : void 0))
          props.push({ type: "newline", offset: -1, indent, source: "\n" });
        for (const key of Object.keys(token))
          if (key !== "type" && key !== "offset")
            delete token[key];
        Object.assign(token, { type: "block-scalar", indent, props, source: body });
      }
    }
    function addEndtoBlockProps(props, end) {
      if (end)
        for (const st of end)
          switch (st.type) {
            case "space":
            case "comment":
              props.push(st);
              break;
            case "newline":
              props.push(st);
              return true;
          }
      return false;
    }
    function setFlowScalarValue(token, source, type) {
      switch (token.type) {
        case "scalar":
        case "double-quoted-scalar":
        case "single-quoted-scalar":
          token.type = type;
          token.source = source;
          break;
        case "block-scalar": {
          const end = token.props.slice(1);
          let oa = source.length;
          if (token.props[0].type === "block-scalar-header")
            oa -= token.props[0].source.length;
          for (const tok of end)
            tok.offset += oa;
          delete token.props;
          Object.assign(token, { type, source, end });
          break;
        }
        case "block-map":
        case "block-seq": {
          const offset = token.offset + source.length;
          const nl = { type: "newline", offset, indent: token.indent, source: "\n" };
          delete token.items;
          Object.assign(token, { type, source, end: [nl] });
          break;
        }
        default: {
          const indent = "indent" in token ? token.indent : -1;
          const end = "end" in token && Array.isArray(token.end) ? token.end.filter((st) => st.type === "space" || st.type === "comment" || st.type === "newline") : [];
          for (const key of Object.keys(token))
            if (key !== "type" && key !== "offset")
              delete token[key];
          Object.assign(token, { type, indent, source, end });
        }
      }
    }
    exports2.createScalarToken = createScalarToken;
    exports2.resolveAsScalar = resolveAsScalar;
    exports2.setScalarValue = setScalarValue;
  }
});

// ../../node_modules/yaml/dist/parse/cst-stringify.js
var require_cst_stringify = __commonJS({
  "../../node_modules/yaml/dist/parse/cst-stringify.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var stringify = (cst) => "type" in cst ? stringifyToken(cst) : stringifyItem(cst);
    function stringifyToken(token) {
      switch (token.type) {
        case "block-scalar": {
          let res = "";
          for (const tok of token.props)
            res += stringifyToken(tok);
          return res + token.source;
        }
        case "block-map":
        case "block-seq": {
          let res = "";
          for (const item of token.items)
            res += stringifyItem(item);
          return res;
        }
        case "flow-collection": {
          let res = token.start.source;
          for (const item of token.items)
            res += stringifyItem(item);
          for (const st of token.end)
            res += st.source;
          return res;
        }
        case "document": {
          let res = stringifyItem(token);
          if (token.end)
            for (const st of token.end)
              res += st.source;
          return res;
        }
        default: {
          let res = token.source;
          if ("end" in token && token.end)
            for (const st of token.end)
              res += st.source;
          return res;
        }
      }
    }
    function stringifyItem({ start, key, sep: sep3, value }) {
      let res = "";
      for (const st of start)
        res += st.source;
      if (key)
        res += stringifyToken(key);
      if (sep3)
        for (const st of sep3)
          res += st.source;
      if (value)
        res += stringifyToken(value);
      return res;
    }
    exports2.stringify = stringify;
  }
});

// ../../node_modules/yaml/dist/parse/cst-visit.js
var require_cst_visit = __commonJS({
  "../../node_modules/yaml/dist/parse/cst-visit.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var BREAK = /* @__PURE__ */ Symbol("break visit");
    var SKIP = /* @__PURE__ */ Symbol("skip children");
    var REMOVE = /* @__PURE__ */ Symbol("remove item");
    function visit(cst, visitor) {
      if ("type" in cst && cst.type === "document")
        cst = { start: cst.start, value: cst.value };
      _visit(Object.freeze([]), cst, visitor);
    }
    visit.BREAK = BREAK;
    visit.SKIP = SKIP;
    visit.REMOVE = REMOVE;
    visit.itemAtPath = (cst, path) => {
      let item = cst;
      for (const [field, index] of path) {
        const tok = item?.[field];
        if (tok && "items" in tok) {
          item = tok.items[index];
        } else
          return void 0;
      }
      return item;
    };
    visit.parentCollection = (cst, path) => {
      const parent = visit.itemAtPath(cst, path.slice(0, -1));
      const field = path[path.length - 1][0];
      const coll = parent?.[field];
      if (coll && "items" in coll)
        return coll;
      throw new Error("Parent collection not found");
    };
    function _visit(path, item, visitor) {
      let ctrl = visitor(item, path);
      if (typeof ctrl === "symbol")
        return ctrl;
      for (const field of ["key", "value"]) {
        const token = item[field];
        if (token && "items" in token) {
          for (let i = 0; i < token.items.length; ++i) {
            const ci = _visit(Object.freeze(path.concat([[field, i]])), token.items[i], visitor);
            if (typeof ci === "number")
              i = ci - 1;
            else if (ci === BREAK)
              return BREAK;
            else if (ci === REMOVE) {
              token.items.splice(i, 1);
              i -= 1;
            }
          }
          if (typeof ctrl === "function" && field === "key")
            ctrl = ctrl(item, path);
        }
      }
      return typeof ctrl === "function" ? ctrl(item, path) : ctrl;
    }
    exports2.visit = visit;
  }
});

// ../../node_modules/yaml/dist/parse/cst.js
var require_cst = __commonJS({
  "../../node_modules/yaml/dist/parse/cst.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var cstScalar = require_cst_scalar();
    var cstStringify = require_cst_stringify();
    var cstVisit = require_cst_visit();
    var BOM = "\uFEFF";
    var DOCUMENT = "";
    var FLOW_END = "";
    var SCALAR = "";
    var isCollection = (token) => !!token && "items" in token;
    var isScalar = (token) => !!token && (token.type === "scalar" || token.type === "single-quoted-scalar" || token.type === "double-quoted-scalar" || token.type === "block-scalar");
    function prettyToken(token) {
      switch (token) {
        case BOM:
          return "<BOM>";
        case DOCUMENT:
          return "<DOC>";
        case FLOW_END:
          return "<FLOW_END>";
        case SCALAR:
          return "<SCALAR>";
        default:
          return JSON.stringify(token);
      }
    }
    function tokenType(source) {
      switch (source) {
        case BOM:
          return "byte-order-mark";
        case DOCUMENT:
          return "doc-mode";
        case FLOW_END:
          return "flow-error-end";
        case SCALAR:
          return "scalar";
        case "---":
          return "doc-start";
        case "...":
          return "doc-end";
        case "":
        case "\n":
        case "\r\n":
          return "newline";
        case "-":
          return "seq-item-ind";
        case "?":
          return "explicit-key-ind";
        case ":":
          return "map-value-ind";
        case "{":
          return "flow-map-start";
        case "}":
          return "flow-map-end";
        case "[":
          return "flow-seq-start";
        case "]":
          return "flow-seq-end";
        case ",":
          return "comma";
      }
      switch (source[0]) {
        case " ":
        case "	":
          return "space";
        case "#":
          return "comment";
        case "%":
          return "directive-line";
        case "*":
          return "alias";
        case "&":
          return "anchor";
        case "!":
          return "tag";
        case "'":
          return "single-quoted-scalar";
        case '"':
          return "double-quoted-scalar";
        case "|":
        case ">":
          return "block-scalar-header";
      }
      return null;
    }
    exports2.createScalarToken = cstScalar.createScalarToken;
    exports2.resolveAsScalar = cstScalar.resolveAsScalar;
    exports2.setScalarValue = cstScalar.setScalarValue;
    exports2.stringify = cstStringify.stringify;
    exports2.visit = cstVisit.visit;
    exports2.BOM = BOM;
    exports2.DOCUMENT = DOCUMENT;
    exports2.FLOW_END = FLOW_END;
    exports2.SCALAR = SCALAR;
    exports2.isCollection = isCollection;
    exports2.isScalar = isScalar;
    exports2.prettyToken = prettyToken;
    exports2.tokenType = tokenType;
  }
});

// ../../node_modules/yaml/dist/parse/lexer.js
var require_lexer = __commonJS({
  "../../node_modules/yaml/dist/parse/lexer.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var cst = require_cst();
    function isEmpty(ch) {
      switch (ch) {
        case void 0:
        case " ":
        case "\n":
        case "\r":
        case "	":
          return true;
        default:
          return false;
      }
    }
    var hexDigits = new Set("0123456789ABCDEFabcdef");
    var tagChars = new Set("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-#;/?:@&=+$_.!~*'()");
    var flowIndicatorChars = new Set(",[]{}");
    var invalidAnchorChars = new Set(" ,[]{}\n\r	");
    var isNotAnchorChar = (ch) => !ch || invalidAnchorChars.has(ch);
    var Lexer = class {
      constructor() {
        this.atEnd = false;
        this.blockScalarIndent = -1;
        this.blockScalarKeep = false;
        this.buffer = "";
        this.flowKey = false;
        this.flowLevel = 0;
        this.indentNext = 0;
        this.indentValue = 0;
        this.lineEndPos = null;
        this.next = null;
        this.pos = 0;
      }
      /**
       * Generate YAML tokens from the `source` string. If `incomplete`,
       * a part of the last line may be left as a buffer for the next call.
       *
       * @returns A generator of lexical tokens
       */
      *lex(source, incomplete = false) {
        if (source) {
          if (typeof source !== "string")
            throw TypeError("source is not a string");
          this.buffer = this.buffer ? this.buffer + source : source;
          this.lineEndPos = null;
        }
        this.atEnd = !incomplete;
        let next = this.next ?? "stream";
        while (next && (incomplete || this.hasChars(1)))
          next = yield* this.parseNext(next);
      }
      atLineEnd() {
        let i = this.pos;
        let ch = this.buffer[i];
        while (ch === " " || ch === "	")
          ch = this.buffer[++i];
        if (!ch || ch === "#" || ch === "\n")
          return true;
        if (ch === "\r")
          return this.buffer[i + 1] === "\n";
        return false;
      }
      charAt(n) {
        return this.buffer[this.pos + n];
      }
      continueScalar(offset) {
        let ch = this.buffer[offset];
        if (this.indentNext > 0) {
          let indent = 0;
          while (ch === " ")
            ch = this.buffer[++indent + offset];
          if (ch === "\r") {
            const next = this.buffer[indent + offset + 1];
            if (next === "\n" || !next && !this.atEnd)
              return offset + indent + 1;
          }
          return ch === "\n" || indent >= this.indentNext || !ch && !this.atEnd ? offset + indent : -1;
        }
        if (ch === "-" || ch === ".") {
          const dt = this.buffer.substr(offset, 3);
          if ((dt === "---" || dt === "...") && isEmpty(this.buffer[offset + 3]))
            return -1;
        }
        return offset;
      }
      getLine() {
        let end = this.lineEndPos;
        if (typeof end !== "number" || end !== -1 && end < this.pos) {
          end = this.buffer.indexOf("\n", this.pos);
          this.lineEndPos = end;
        }
        if (end === -1)
          return this.atEnd ? this.buffer.substring(this.pos) : null;
        if (this.buffer[end - 1] === "\r")
          end -= 1;
        return this.buffer.substring(this.pos, end);
      }
      hasChars(n) {
        return this.pos + n <= this.buffer.length;
      }
      setNext(state) {
        this.buffer = this.buffer.substring(this.pos);
        this.pos = 0;
        this.lineEndPos = null;
        this.next = state;
        return null;
      }
      peek(n) {
        return this.buffer.substr(this.pos, n);
      }
      *parseNext(next) {
        switch (next) {
          case "stream":
            return yield* this.parseStream();
          case "line-start":
            return yield* this.parseLineStart();
          case "block-start":
            return yield* this.parseBlockStart();
          case "doc":
            return yield* this.parseDocument();
          case "flow":
            return yield* this.parseFlowCollection();
          case "quoted-scalar":
            return yield* this.parseQuotedScalar();
          case "block-scalar":
            return yield* this.parseBlockScalar();
          case "plain-scalar":
            return yield* this.parsePlainScalar();
        }
      }
      *parseStream() {
        let line = this.getLine();
        if (line === null)
          return this.setNext("stream");
        if (line[0] === cst.BOM) {
          yield* this.pushCount(1);
          line = line.substring(1);
        }
        if (line[0] === "%") {
          let dirEnd = line.length;
          let cs = line.indexOf("#");
          while (cs !== -1) {
            const ch = line[cs - 1];
            if (ch === " " || ch === "	") {
              dirEnd = cs - 1;
              break;
            } else {
              cs = line.indexOf("#", cs + 1);
            }
          }
          while (true) {
            const ch = line[dirEnd - 1];
            if (ch === " " || ch === "	")
              dirEnd -= 1;
            else
              break;
          }
          const n = (yield* this.pushCount(dirEnd)) + (yield* this.pushSpaces(true));
          yield* this.pushCount(line.length - n);
          this.pushNewline();
          return "stream";
        }
        if (this.atLineEnd()) {
          const sp = yield* this.pushSpaces(true);
          yield* this.pushCount(line.length - sp);
          yield* this.pushNewline();
          return "stream";
        }
        yield cst.DOCUMENT;
        return yield* this.parseLineStart();
      }
      *parseLineStart() {
        const ch = this.charAt(0);
        if (!ch && !this.atEnd)
          return this.setNext("line-start");
        if (ch === "-" || ch === ".") {
          if (!this.atEnd && !this.hasChars(4))
            return this.setNext("line-start");
          const s = this.peek(3);
          if ((s === "---" || s === "...") && isEmpty(this.charAt(3))) {
            yield* this.pushCount(3);
            this.indentValue = 0;
            this.indentNext = 0;
            return s === "---" ? "doc" : "stream";
          }
        }
        this.indentValue = yield* this.pushSpaces(false);
        if (this.indentNext > this.indentValue && !isEmpty(this.charAt(1)))
          this.indentNext = this.indentValue;
        return yield* this.parseBlockStart();
      }
      *parseBlockStart() {
        const [ch0, ch1] = this.peek(2);
        if (!ch1 && !this.atEnd)
          return this.setNext("block-start");
        if ((ch0 === "-" || ch0 === "?" || ch0 === ":") && isEmpty(ch1)) {
          const n = (yield* this.pushCount(1)) + (yield* this.pushSpaces(true));
          this.indentNext = this.indentValue + 1;
          this.indentValue += n;
          return "block-start";
        }
        return "doc";
      }
      *parseDocument() {
        yield* this.pushSpaces(true);
        const line = this.getLine();
        if (line === null)
          return this.setNext("doc");
        let n = yield* this.pushIndicators();
        switch (line[n]) {
          case "#":
            yield* this.pushCount(line.length - n);
          // fallthrough
          case void 0:
            yield* this.pushNewline();
            return yield* this.parseLineStart();
          case "{":
          case "[":
            yield* this.pushCount(1);
            this.flowKey = false;
            this.flowLevel = 1;
            return "flow";
          case "}":
          case "]":
            yield* this.pushCount(1);
            return "doc";
          case "*":
            yield* this.pushUntil(isNotAnchorChar);
            return "doc";
          case '"':
          case "'":
            return yield* this.parseQuotedScalar();
          case "|":
          case ">":
            n += yield* this.parseBlockScalarHeader();
            n += yield* this.pushSpaces(true);
            yield* this.pushCount(line.length - n);
            yield* this.pushNewline();
            return yield* this.parseBlockScalar();
          default:
            return yield* this.parsePlainScalar();
        }
      }
      *parseFlowCollection() {
        let nl, sp;
        let indent = -1;
        do {
          nl = yield* this.pushNewline();
          if (nl > 0) {
            sp = yield* this.pushSpaces(false);
            this.indentValue = indent = sp;
          } else {
            sp = 0;
          }
          sp += yield* this.pushSpaces(true);
        } while (nl + sp > 0);
        const line = this.getLine();
        if (line === null)
          return this.setNext("flow");
        if (indent !== -1 && indent < this.indentNext && line[0] !== "#" || indent === 0 && (line.startsWith("---") || line.startsWith("...")) && isEmpty(line[3])) {
          const atFlowEndMarker = indent === this.indentNext - 1 && this.flowLevel === 1 && (line[0] === "]" || line[0] === "}");
          if (!atFlowEndMarker) {
            this.flowLevel = 0;
            yield cst.FLOW_END;
            return yield* this.parseLineStart();
          }
        }
        let n = 0;
        while (line[n] === ",") {
          n += yield* this.pushCount(1);
          n += yield* this.pushSpaces(true);
          this.flowKey = false;
        }
        n += yield* this.pushIndicators();
        switch (line[n]) {
          case void 0:
            return "flow";
          case "#":
            yield* this.pushCount(line.length - n);
            return "flow";
          case "{":
          case "[":
            yield* this.pushCount(1);
            this.flowKey = false;
            this.flowLevel += 1;
            return "flow";
          case "}":
          case "]":
            yield* this.pushCount(1);
            this.flowKey = true;
            this.flowLevel -= 1;
            return this.flowLevel ? "flow" : "doc";
          case "*":
            yield* this.pushUntil(isNotAnchorChar);
            return "flow";
          case '"':
          case "'":
            this.flowKey = true;
            return yield* this.parseQuotedScalar();
          case ":": {
            const next = this.charAt(1);
            if (this.flowKey || isEmpty(next) || next === ",") {
              this.flowKey = false;
              yield* this.pushCount(1);
              yield* this.pushSpaces(true);
              return "flow";
            }
          }
          // fallthrough
          default:
            this.flowKey = false;
            return yield* this.parsePlainScalar();
        }
      }
      *parseQuotedScalar() {
        const quote = this.charAt(0);
        let end = this.buffer.indexOf(quote, this.pos + 1);
        if (quote === "'") {
          while (end !== -1 && this.buffer[end + 1] === "'")
            end = this.buffer.indexOf("'", end + 2);
        } else {
          while (end !== -1) {
            let n = 0;
            while (this.buffer[end - 1 - n] === "\\")
              n += 1;
            if (n % 2 === 0)
              break;
            end = this.buffer.indexOf('"', end + 1);
          }
        }
        const qb = this.buffer.substring(0, end);
        let nl = qb.indexOf("\n", this.pos);
        if (nl !== -1) {
          while (nl !== -1) {
            const cs = this.continueScalar(nl + 1);
            if (cs === -1)
              break;
            nl = qb.indexOf("\n", cs);
          }
          if (nl !== -1) {
            end = nl - (qb[nl - 1] === "\r" ? 2 : 1);
          }
        }
        if (end === -1) {
          if (!this.atEnd)
            return this.setNext("quoted-scalar");
          end = this.buffer.length;
        }
        yield* this.pushToIndex(end + 1, false);
        return this.flowLevel ? "flow" : "doc";
      }
      *parseBlockScalarHeader() {
        this.blockScalarIndent = -1;
        this.blockScalarKeep = false;
        let i = this.pos;
        while (true) {
          const ch = this.buffer[++i];
          if (ch === "+")
            this.blockScalarKeep = true;
          else if (ch > "0" && ch <= "9")
            this.blockScalarIndent = Number(ch) - 1;
          else if (ch !== "-")
            break;
        }
        return yield* this.pushUntil((ch) => isEmpty(ch) || ch === "#");
      }
      *parseBlockScalar() {
        let nl = this.pos - 1;
        let indent = 0;
        let ch;
        loop: for (let i2 = this.pos; ch = this.buffer[i2]; ++i2) {
          switch (ch) {
            case " ":
              indent += 1;
              break;
            case "\n":
              nl = i2;
              indent = 0;
              break;
            case "\r": {
              const next = this.buffer[i2 + 1];
              if (!next && !this.atEnd)
                return this.setNext("block-scalar");
              if (next === "\n")
                break;
            }
            // fallthrough
            default:
              break loop;
          }
        }
        if (!ch && !this.atEnd)
          return this.setNext("block-scalar");
        if (indent >= this.indentNext) {
          if (this.blockScalarIndent === -1)
            this.indentNext = indent;
          else {
            this.indentNext = this.blockScalarIndent + (this.indentNext === 0 ? 1 : this.indentNext);
          }
          do {
            const cs = this.continueScalar(nl + 1);
            if (cs === -1)
              break;
            nl = this.buffer.indexOf("\n", cs);
          } while (nl !== -1);
          if (nl === -1) {
            if (!this.atEnd)
              return this.setNext("block-scalar");
            nl = this.buffer.length;
          }
        }
        let i = nl + 1;
        ch = this.buffer[i];
        while (ch === " ")
          ch = this.buffer[++i];
        if (ch === "	") {
          while (ch === "	" || ch === " " || ch === "\r" || ch === "\n")
            ch = this.buffer[++i];
          nl = i - 1;
        } else if (!this.blockScalarKeep) {
          do {
            let i2 = nl - 1;
            let ch2 = this.buffer[i2];
            if (ch2 === "\r")
              ch2 = this.buffer[--i2];
            const lastChar = i2;
            while (ch2 === " ")
              ch2 = this.buffer[--i2];
            if (ch2 === "\n" && i2 >= this.pos && i2 + 1 + indent > lastChar)
              nl = i2;
            else
              break;
          } while (true);
        }
        yield cst.SCALAR;
        yield* this.pushToIndex(nl + 1, true);
        return yield* this.parseLineStart();
      }
      *parsePlainScalar() {
        const inFlow = this.flowLevel > 0;
        let end = this.pos - 1;
        let i = this.pos - 1;
        let ch;
        while (ch = this.buffer[++i]) {
          if (ch === ":") {
            const next = this.buffer[i + 1];
            if (isEmpty(next) || inFlow && flowIndicatorChars.has(next))
              break;
            end = i;
          } else if (isEmpty(ch)) {
            let next = this.buffer[i + 1];
            if (ch === "\r") {
              if (next === "\n") {
                i += 1;
                ch = "\n";
                next = this.buffer[i + 1];
              } else
                end = i;
            }
            if (next === "#" || inFlow && flowIndicatorChars.has(next))
              break;
            if (ch === "\n") {
              const cs = this.continueScalar(i + 1);
              if (cs === -1)
                break;
              i = Math.max(i, cs - 2);
            }
          } else {
            if (inFlow && flowIndicatorChars.has(ch))
              break;
            end = i;
          }
        }
        if (!ch && !this.atEnd)
          return this.setNext("plain-scalar");
        yield cst.SCALAR;
        yield* this.pushToIndex(end + 1, true);
        return inFlow ? "flow" : "doc";
      }
      *pushCount(n) {
        if (n > 0) {
          yield this.buffer.substr(this.pos, n);
          this.pos += n;
          return n;
        }
        return 0;
      }
      *pushToIndex(i, allowEmpty) {
        const s = this.buffer.slice(this.pos, i);
        if (s) {
          yield s;
          this.pos += s.length;
          return s.length;
        } else if (allowEmpty)
          yield "";
        return 0;
      }
      *pushIndicators() {
        let n = 0;
        loop: while (true) {
          switch (this.charAt(0)) {
            case "!":
              n += yield* this.pushTag();
              n += yield* this.pushSpaces(true);
              continue loop;
            case "&":
              n += yield* this.pushUntil(isNotAnchorChar);
              n += yield* this.pushSpaces(true);
              continue loop;
            case "-":
            // this is an error
            case "?":
            // this is an error outside flow collections
            case ":": {
              const inFlow = this.flowLevel > 0;
              const ch1 = this.charAt(1);
              if (isEmpty(ch1) || inFlow && flowIndicatorChars.has(ch1)) {
                if (!inFlow)
                  this.indentNext = this.indentValue + 1;
                else if (this.flowKey)
                  this.flowKey = false;
                n += yield* this.pushCount(1);
                n += yield* this.pushSpaces(true);
                continue loop;
              }
            }
          }
          break loop;
        }
        return n;
      }
      *pushTag() {
        if (this.charAt(1) === "<") {
          let i = this.pos + 2;
          let ch = this.buffer[i];
          while (!isEmpty(ch) && ch !== ">")
            ch = this.buffer[++i];
          return yield* this.pushToIndex(ch === ">" ? i + 1 : i, false);
        } else {
          let i = this.pos + 1;
          let ch = this.buffer[i];
          while (ch) {
            if (tagChars.has(ch))
              ch = this.buffer[++i];
            else if (ch === "%" && hexDigits.has(this.buffer[i + 1]) && hexDigits.has(this.buffer[i + 2])) {
              ch = this.buffer[i += 3];
            } else
              break;
          }
          return yield* this.pushToIndex(i, false);
        }
      }
      *pushNewline() {
        const ch = this.buffer[this.pos];
        if (ch === "\n")
          return yield* this.pushCount(1);
        else if (ch === "\r" && this.charAt(1) === "\n")
          return yield* this.pushCount(2);
        else
          return 0;
      }
      *pushSpaces(allowTabs) {
        let i = this.pos - 1;
        let ch;
        do {
          ch = this.buffer[++i];
        } while (ch === " " || allowTabs && ch === "	");
        const n = i - this.pos;
        if (n > 0) {
          yield this.buffer.substr(this.pos, n);
          this.pos = i;
        }
        return n;
      }
      *pushUntil(test) {
        let i = this.pos;
        let ch = this.buffer[i];
        while (!test(ch))
          ch = this.buffer[++i];
        return yield* this.pushToIndex(i, false);
      }
    };
    exports2.Lexer = Lexer;
  }
});

// ../../node_modules/yaml/dist/parse/line-counter.js
var require_line_counter = __commonJS({
  "../../node_modules/yaml/dist/parse/line-counter.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var LineCounter = class {
      constructor() {
        this.lineStarts = [];
        this.addNewLine = (offset) => this.lineStarts.push(offset);
        this.linePos = (offset) => {
          let low = 0;
          let high = this.lineStarts.length;
          while (low < high) {
            const mid = low + high >> 1;
            if (this.lineStarts[mid] < offset)
              low = mid + 1;
            else
              high = mid;
          }
          if (this.lineStarts[low] === offset)
            return { line: low + 1, col: 1 };
          if (low === 0)
            return { line: 0, col: offset };
          const start = this.lineStarts[low - 1];
          return { line: low, col: offset - start + 1 };
        };
      }
    };
    exports2.LineCounter = LineCounter;
  }
});

// ../../node_modules/yaml/dist/parse/parser.js
var require_parser = __commonJS({
  "../../node_modules/yaml/dist/parse/parser.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var node_process = require("process");
    var cst = require_cst();
    var lexer = require_lexer();
    function includesToken(list, type) {
      for (let i = 0; i < list.length; ++i)
        if (list[i].type === type)
          return true;
      return false;
    }
    function findNonEmptyIndex(list) {
      for (let i = 0; i < list.length; ++i) {
        switch (list[i].type) {
          case "space":
          case "comment":
          case "newline":
            break;
          default:
            return i;
        }
      }
      return -1;
    }
    function isFlowToken(token) {
      switch (token?.type) {
        case "alias":
        case "scalar":
        case "single-quoted-scalar":
        case "double-quoted-scalar":
        case "flow-collection":
          return true;
        default:
          return false;
      }
    }
    function getPrevProps(parent) {
      switch (parent.type) {
        case "document":
          return parent.start;
        case "block-map": {
          const it = parent.items[parent.items.length - 1];
          return it.sep ?? it.start;
        }
        case "block-seq":
          return parent.items[parent.items.length - 1].start;
        /* istanbul ignore next should not happen */
        default:
          return [];
      }
    }
    function getFirstKeyStartProps(prev) {
      if (prev.length === 0)
        return [];
      let i = prev.length;
      loop: while (--i >= 0) {
        switch (prev[i].type) {
          case "doc-start":
          case "explicit-key-ind":
          case "map-value-ind":
          case "seq-item-ind":
          case "newline":
            break loop;
        }
      }
      while (prev[++i]?.type === "space") {
      }
      return prev.splice(i, prev.length);
    }
    function arrayPushArray(target, source) {
      if (source.length < 1e5)
        Array.prototype.push.apply(target, source);
      else
        for (let i = 0; i < source.length; ++i)
          target.push(source[i]);
    }
    function fixFlowSeqItems(fc) {
      if (fc.start.type === "flow-seq-start") {
        for (const it of fc.items) {
          if (it.sep && !it.value && !includesToken(it.start, "explicit-key-ind") && !includesToken(it.sep, "map-value-ind")) {
            if (it.key)
              it.value = it.key;
            delete it.key;
            if (isFlowToken(it.value)) {
              if (it.value.end)
                arrayPushArray(it.value.end, it.sep);
              else
                it.value.end = it.sep;
            } else
              arrayPushArray(it.start, it.sep);
            delete it.sep;
          }
        }
      }
    }
    var Parser = class {
      /**
       * @param onNewLine - If defined, called separately with the start position of
       *   each new line (in `parse()`, including the start of input).
       */
      constructor(onNewLine) {
        this.atNewLine = true;
        this.atScalar = false;
        this.indent = 0;
        this.offset = 0;
        this.onKeyLine = false;
        this.stack = [];
        this.source = "";
        this.type = "";
        this.lexer = new lexer.Lexer();
        this.onNewLine = onNewLine;
      }
      /**
       * Parse `source` as a YAML stream.
       * If `incomplete`, a part of the last line may be left as a buffer for the next call.
       *
       * Errors are not thrown, but yielded as `{ type: 'error', message }` tokens.
       *
       * @returns A generator of tokens representing each directive, document, and other structure.
       */
      *parse(source, incomplete = false) {
        if (this.onNewLine && this.offset === 0)
          this.onNewLine(0);
        for (const lexeme of this.lexer.lex(source, incomplete))
          yield* this.next(lexeme);
        if (!incomplete)
          yield* this.end();
      }
      /**
       * Advance the parser by the `source` of one lexical token.
       */
      *next(source) {
        this.source = source;
        if (node_process.env.LOG_TOKENS)
          console.log("|", cst.prettyToken(source));
        if (this.atScalar) {
          this.atScalar = false;
          yield* this.step();
          this.offset += source.length;
          return;
        }
        const type = cst.tokenType(source);
        if (!type) {
          const message = `Not a YAML token: ${source}`;
          yield* this.pop({ type: "error", offset: this.offset, message, source });
          this.offset += source.length;
        } else if (type === "scalar") {
          this.atNewLine = false;
          this.atScalar = true;
          this.type = "scalar";
        } else {
          this.type = type;
          yield* this.step();
          switch (type) {
            case "newline":
              this.atNewLine = true;
              this.indent = 0;
              if (this.onNewLine)
                this.onNewLine(this.offset + source.length);
              break;
            case "space":
              if (this.atNewLine && source[0] === " ")
                this.indent += source.length;
              break;
            case "explicit-key-ind":
            case "map-value-ind":
            case "seq-item-ind":
              if (this.atNewLine)
                this.indent += source.length;
              break;
            case "doc-mode":
            case "flow-error-end":
              return;
            default:
              this.atNewLine = false;
          }
          this.offset += source.length;
        }
      }
      /** Call at end of input to push out any remaining constructions */
      *end() {
        while (this.stack.length > 0)
          yield* this.pop();
      }
      get sourceToken() {
        const st = {
          type: this.type,
          offset: this.offset,
          indent: this.indent,
          source: this.source
        };
        return st;
      }
      *step() {
        const top = this.peek(1);
        if (this.type === "doc-end" && top?.type !== "doc-end") {
          while (this.stack.length > 0)
            yield* this.pop();
          this.stack.push({
            type: "doc-end",
            offset: this.offset,
            source: this.source
          });
          return;
        }
        if (!top)
          return yield* this.stream();
        switch (top.type) {
          case "document":
            return yield* this.document(top);
          case "alias":
          case "scalar":
          case "single-quoted-scalar":
          case "double-quoted-scalar":
            return yield* this.scalar(top);
          case "block-scalar":
            return yield* this.blockScalar(top);
          case "block-map":
            return yield* this.blockMap(top);
          case "block-seq":
            return yield* this.blockSequence(top);
          case "flow-collection":
            return yield* this.flowCollection(top);
          case "doc-end":
            return yield* this.documentEnd(top);
        }
        yield* this.pop();
      }
      peek(n) {
        return this.stack[this.stack.length - n];
      }
      *pop(error) {
        const token = error ?? this.stack.pop();
        if (!token) {
          const message = "Tried to pop an empty stack";
          yield { type: "error", offset: this.offset, source: "", message };
        } else if (this.stack.length === 0) {
          yield token;
        } else {
          const top = this.peek(1);
          if (token.type === "block-scalar") {
            token.indent = "indent" in top ? top.indent : 0;
          } else if (token.type === "flow-collection" && top.type === "document") {
            token.indent = 0;
          }
          if (token.type === "flow-collection")
            fixFlowSeqItems(token);
          switch (top.type) {
            case "document":
              top.value = token;
              break;
            case "block-scalar":
              top.props.push(token);
              break;
            case "block-map": {
              const it = top.items[top.items.length - 1];
              if (it.value) {
                top.items.push({ start: [], key: token, sep: [] });
                this.onKeyLine = true;
                return;
              } else if (it.sep) {
                it.value = token;
              } else {
                Object.assign(it, { key: token, sep: [] });
                this.onKeyLine = !it.explicitKey;
                return;
              }
              break;
            }
            case "block-seq": {
              const it = top.items[top.items.length - 1];
              if (it.value)
                top.items.push({ start: [], value: token });
              else
                it.value = token;
              break;
            }
            case "flow-collection": {
              const it = top.items[top.items.length - 1];
              if (!it || it.value)
                top.items.push({ start: [], key: token, sep: [] });
              else if (it.sep)
                it.value = token;
              else
                Object.assign(it, { key: token, sep: [] });
              return;
            }
            /* istanbul ignore next should not happen */
            default:
              yield* this.pop();
              yield* this.pop(token);
          }
          if ((top.type === "document" || top.type === "block-map" || top.type === "block-seq") && (token.type === "block-map" || token.type === "block-seq")) {
            const last = token.items[token.items.length - 1];
            if (last && !last.sep && !last.value && last.start.length > 0 && findNonEmptyIndex(last.start) === -1 && (token.indent === 0 || last.start.every((st) => st.type !== "comment" || st.indent < token.indent))) {
              if (top.type === "document")
                top.end = last.start;
              else
                top.items.push({ start: last.start });
              token.items.splice(-1, 1);
            }
          }
        }
      }
      *stream() {
        switch (this.type) {
          case "directive-line":
            yield { type: "directive", offset: this.offset, source: this.source };
            return;
          case "byte-order-mark":
          case "space":
          case "comment":
          case "newline":
            yield this.sourceToken;
            return;
          case "doc-mode":
          case "doc-start": {
            const doc = {
              type: "document",
              offset: this.offset,
              start: []
            };
            if (this.type === "doc-start")
              doc.start.push(this.sourceToken);
            this.stack.push(doc);
            return;
          }
        }
        yield {
          type: "error",
          offset: this.offset,
          message: `Unexpected ${this.type} token in YAML stream`,
          source: this.source
        };
      }
      *document(doc) {
        if (doc.value)
          return yield* this.lineEnd(doc);
        switch (this.type) {
          case "doc-start": {
            if (findNonEmptyIndex(doc.start) !== -1) {
              yield* this.pop();
              yield* this.step();
            } else
              doc.start.push(this.sourceToken);
            return;
          }
          case "anchor":
          case "tag":
          case "space":
          case "comment":
          case "newline":
            doc.start.push(this.sourceToken);
            return;
        }
        const bv = this.startBlockValue(doc);
        if (bv)
          this.stack.push(bv);
        else {
          yield {
            type: "error",
            offset: this.offset,
            message: `Unexpected ${this.type} token in YAML document`,
            source: this.source
          };
        }
      }
      *scalar(scalar) {
        if (this.type === "map-value-ind") {
          const prev = getPrevProps(this.peek(2));
          const start = getFirstKeyStartProps(prev);
          let sep3;
          if (scalar.end) {
            sep3 = scalar.end;
            sep3.push(this.sourceToken);
            delete scalar.end;
          } else
            sep3 = [this.sourceToken];
          const map = {
            type: "block-map",
            offset: scalar.offset,
            indent: scalar.indent,
            items: [{ start, key: scalar, sep: sep3 }]
          };
          this.onKeyLine = true;
          this.stack[this.stack.length - 1] = map;
        } else
          yield* this.lineEnd(scalar);
      }
      *blockScalar(scalar) {
        switch (this.type) {
          case "space":
          case "comment":
          case "newline":
            scalar.props.push(this.sourceToken);
            return;
          case "scalar":
            scalar.source = this.source;
            this.atNewLine = true;
            this.indent = 0;
            if (this.onNewLine) {
              let nl = this.source.indexOf("\n") + 1;
              while (nl !== 0) {
                this.onNewLine(this.offset + nl);
                nl = this.source.indexOf("\n", nl) + 1;
              }
            }
            yield* this.pop();
            break;
          /* istanbul ignore next should not happen */
          default:
            yield* this.pop();
            yield* this.step();
        }
      }
      *blockMap(map) {
        const it = map.items[map.items.length - 1];
        switch (this.type) {
          case "newline":
            this.onKeyLine = false;
            if (it.value) {
              const end = "end" in it.value ? it.value.end : void 0;
              const last = Array.isArray(end) ? end[end.length - 1] : void 0;
              if (last?.type === "comment")
                end?.push(this.sourceToken);
              else
                map.items.push({ start: [this.sourceToken] });
            } else if (it.sep) {
              it.sep.push(this.sourceToken);
            } else {
              it.start.push(this.sourceToken);
            }
            return;
          case "space":
          case "comment":
            if (it.value) {
              map.items.push({ start: [this.sourceToken] });
            } else if (it.sep) {
              it.sep.push(this.sourceToken);
            } else {
              if (this.atIndentedComment(it.start, map.indent)) {
                const prev = map.items[map.items.length - 2];
                const end = prev?.value?.end;
                if (Array.isArray(end)) {
                  arrayPushArray(end, it.start);
                  end.push(this.sourceToken);
                  map.items.pop();
                  return;
                }
              }
              it.start.push(this.sourceToken);
            }
            return;
        }
        if (this.indent >= map.indent) {
          const atMapIndent = !this.onKeyLine && this.indent === map.indent;
          const atNextItem = atMapIndent && (it.sep || it.explicitKey) && this.type !== "seq-item-ind";
          let start = [];
          if (atNextItem && it.sep && !it.value) {
            const nl = [];
            for (let i = 0; i < it.sep.length; ++i) {
              const st = it.sep[i];
              switch (st.type) {
                case "newline":
                  nl.push(i);
                  break;
                case "space":
                  break;
                case "comment":
                  if (st.indent > map.indent)
                    nl.length = 0;
                  break;
                default:
                  nl.length = 0;
              }
            }
            if (nl.length >= 2)
              start = it.sep.splice(nl[1]);
          }
          switch (this.type) {
            case "anchor":
            case "tag":
              if (atNextItem || it.value) {
                start.push(this.sourceToken);
                map.items.push({ start });
                this.onKeyLine = true;
              } else if (it.sep) {
                it.sep.push(this.sourceToken);
              } else {
                it.start.push(this.sourceToken);
              }
              return;
            case "explicit-key-ind":
              if (!it.sep && !it.explicitKey) {
                it.start.push(this.sourceToken);
                it.explicitKey = true;
              } else if (atNextItem || it.value) {
                start.push(this.sourceToken);
                map.items.push({ start, explicitKey: true });
              } else {
                this.stack.push({
                  type: "block-map",
                  offset: this.offset,
                  indent: this.indent,
                  items: [{ start: [this.sourceToken], explicitKey: true }]
                });
              }
              this.onKeyLine = true;
              return;
            case "map-value-ind":
              if (it.explicitKey) {
                if (!it.sep) {
                  if (includesToken(it.start, "newline")) {
                    Object.assign(it, { key: null, sep: [this.sourceToken] });
                  } else {
                    const start2 = getFirstKeyStartProps(it.start);
                    this.stack.push({
                      type: "block-map",
                      offset: this.offset,
                      indent: this.indent,
                      items: [{ start: start2, key: null, sep: [this.sourceToken] }]
                    });
                  }
                } else if (it.value) {
                  map.items.push({ start: [], key: null, sep: [this.sourceToken] });
                } else if (includesToken(it.sep, "map-value-ind")) {
                  this.stack.push({
                    type: "block-map",
                    offset: this.offset,
                    indent: this.indent,
                    items: [{ start, key: null, sep: [this.sourceToken] }]
                  });
                } else if (isFlowToken(it.key) && !includesToken(it.sep, "newline")) {
                  const start2 = getFirstKeyStartProps(it.start);
                  const key = it.key;
                  const sep3 = it.sep;
                  sep3.push(this.sourceToken);
                  delete it.key;
                  delete it.sep;
                  this.stack.push({
                    type: "block-map",
                    offset: this.offset,
                    indent: this.indent,
                    items: [{ start: start2, key, sep: sep3 }]
                  });
                } else if (start.length > 0) {
                  it.sep = it.sep.concat(start, this.sourceToken);
                } else {
                  it.sep.push(this.sourceToken);
                }
              } else {
                if (!it.sep) {
                  Object.assign(it, { key: null, sep: [this.sourceToken] });
                } else if (it.value || atNextItem) {
                  map.items.push({ start, key: null, sep: [this.sourceToken] });
                } else if (includesToken(it.sep, "map-value-ind")) {
                  this.stack.push({
                    type: "block-map",
                    offset: this.offset,
                    indent: this.indent,
                    items: [{ start: [], key: null, sep: [this.sourceToken] }]
                  });
                } else {
                  it.sep.push(this.sourceToken);
                }
              }
              this.onKeyLine = true;
              return;
            case "alias":
            case "scalar":
            case "single-quoted-scalar":
            case "double-quoted-scalar": {
              const fs = this.flowScalar(this.type);
              if (atNextItem || it.value) {
                map.items.push({ start, key: fs, sep: [] });
                this.onKeyLine = true;
              } else if (it.sep) {
                this.stack.push(fs);
              } else {
                Object.assign(it, { key: fs, sep: [] });
                this.onKeyLine = true;
              }
              return;
            }
            default: {
              const bv = this.startBlockValue(map);
              if (bv) {
                if (bv.type === "block-seq") {
                  if (!it.explicitKey && it.sep && !includesToken(it.sep, "newline")) {
                    yield* this.pop({
                      type: "error",
                      offset: this.offset,
                      message: "Unexpected block-seq-ind on same line with key",
                      source: this.source
                    });
                    return;
                  }
                } else if (atMapIndent) {
                  map.items.push({ start });
                }
                this.stack.push(bv);
                return;
              }
            }
          }
        }
        yield* this.pop();
        yield* this.step();
      }
      *blockSequence(seq) {
        const it = seq.items[seq.items.length - 1];
        switch (this.type) {
          case "newline":
            if (it.value) {
              const end = "end" in it.value ? it.value.end : void 0;
              const last = Array.isArray(end) ? end[end.length - 1] : void 0;
              if (last?.type === "comment")
                end?.push(this.sourceToken);
              else
                seq.items.push({ start: [this.sourceToken] });
            } else
              it.start.push(this.sourceToken);
            return;
          case "space":
          case "comment":
            if (it.value)
              seq.items.push({ start: [this.sourceToken] });
            else {
              if (this.atIndentedComment(it.start, seq.indent)) {
                const prev = seq.items[seq.items.length - 2];
                const end = prev?.value?.end;
                if (Array.isArray(end)) {
                  arrayPushArray(end, it.start);
                  end.push(this.sourceToken);
                  seq.items.pop();
                  return;
                }
              }
              it.start.push(this.sourceToken);
            }
            return;
          case "anchor":
          case "tag":
            if (it.value || this.indent <= seq.indent)
              break;
            it.start.push(this.sourceToken);
            return;
          case "seq-item-ind":
            if (this.indent !== seq.indent)
              break;
            if (it.value || includesToken(it.start, "seq-item-ind"))
              seq.items.push({ start: [this.sourceToken] });
            else
              it.start.push(this.sourceToken);
            return;
        }
        if (this.indent > seq.indent) {
          const bv = this.startBlockValue(seq);
          if (bv) {
            this.stack.push(bv);
            return;
          }
        }
        yield* this.pop();
        yield* this.step();
      }
      *flowCollection(fc) {
        const it = fc.items[fc.items.length - 1];
        if (this.type === "flow-error-end") {
          let top;
          do {
            yield* this.pop();
            top = this.peek(1);
          } while (top?.type === "flow-collection");
        } else if (fc.end.length === 0) {
          switch (this.type) {
            case "comma":
            case "explicit-key-ind":
              if (!it || it.sep)
                fc.items.push({ start: [this.sourceToken] });
              else
                it.start.push(this.sourceToken);
              return;
            case "map-value-ind":
              if (!it || it.value)
                fc.items.push({ start: [], key: null, sep: [this.sourceToken] });
              else if (it.sep)
                it.sep.push(this.sourceToken);
              else
                Object.assign(it, { key: null, sep: [this.sourceToken] });
              return;
            case "space":
            case "comment":
            case "newline":
            case "anchor":
            case "tag":
              if (!it || it.value)
                fc.items.push({ start: [this.sourceToken] });
              else if (it.sep)
                it.sep.push(this.sourceToken);
              else
                it.start.push(this.sourceToken);
              return;
            case "alias":
            case "scalar":
            case "single-quoted-scalar":
            case "double-quoted-scalar": {
              const fs = this.flowScalar(this.type);
              if (!it || it.value)
                fc.items.push({ start: [], key: fs, sep: [] });
              else if (it.sep)
                this.stack.push(fs);
              else
                Object.assign(it, { key: fs, sep: [] });
              return;
            }
            case "flow-map-end":
            case "flow-seq-end":
              fc.end.push(this.sourceToken);
              return;
          }
          const bv = this.startBlockValue(fc);
          if (bv)
            this.stack.push(bv);
          else {
            yield* this.pop();
            yield* this.step();
          }
        } else {
          const parent = this.peek(2);
          if (parent.type === "block-map" && (this.type === "map-value-ind" && parent.indent === fc.indent || this.type === "newline" && !parent.items[parent.items.length - 1].sep)) {
            yield* this.pop();
            yield* this.step();
          } else if (this.type === "map-value-ind" && parent.type !== "flow-collection") {
            const prev = getPrevProps(parent);
            const start = getFirstKeyStartProps(prev);
            fixFlowSeqItems(fc);
            const sep3 = fc.end.splice(1, fc.end.length);
            sep3.push(this.sourceToken);
            const map = {
              type: "block-map",
              offset: fc.offset,
              indent: fc.indent,
              items: [{ start, key: fc, sep: sep3 }]
            };
            this.onKeyLine = true;
            this.stack[this.stack.length - 1] = map;
          } else {
            yield* this.lineEnd(fc);
          }
        }
      }
      flowScalar(type) {
        if (this.onNewLine) {
          let nl = this.source.indexOf("\n") + 1;
          while (nl !== 0) {
            this.onNewLine(this.offset + nl);
            nl = this.source.indexOf("\n", nl) + 1;
          }
        }
        return {
          type,
          offset: this.offset,
          indent: this.indent,
          source: this.source
        };
      }
      startBlockValue(parent) {
        switch (this.type) {
          case "alias":
          case "scalar":
          case "single-quoted-scalar":
          case "double-quoted-scalar":
            return this.flowScalar(this.type);
          case "block-scalar-header":
            return {
              type: "block-scalar",
              offset: this.offset,
              indent: this.indent,
              props: [this.sourceToken],
              source: ""
            };
          case "flow-map-start":
          case "flow-seq-start":
            return {
              type: "flow-collection",
              offset: this.offset,
              indent: this.indent,
              start: this.sourceToken,
              items: [],
              end: []
            };
          case "seq-item-ind":
            return {
              type: "block-seq",
              offset: this.offset,
              indent: this.indent,
              items: [{ start: [this.sourceToken] }]
            };
          case "explicit-key-ind": {
            this.onKeyLine = true;
            const prev = getPrevProps(parent);
            const start = getFirstKeyStartProps(prev);
            start.push(this.sourceToken);
            return {
              type: "block-map",
              offset: this.offset,
              indent: this.indent,
              items: [{ start, explicitKey: true }]
            };
          }
          case "map-value-ind": {
            this.onKeyLine = true;
            const prev = getPrevProps(parent);
            const start = getFirstKeyStartProps(prev);
            return {
              type: "block-map",
              offset: this.offset,
              indent: this.indent,
              items: [{ start, key: null, sep: [this.sourceToken] }]
            };
          }
        }
        return null;
      }
      atIndentedComment(start, indent) {
        if (this.type !== "comment")
          return false;
        if (this.indent <= indent)
          return false;
        return start.every((st) => st.type === "newline" || st.type === "space");
      }
      *documentEnd(docEnd) {
        if (this.type !== "doc-mode") {
          if (docEnd.end)
            docEnd.end.push(this.sourceToken);
          else
            docEnd.end = [this.sourceToken];
          if (this.type === "newline")
            yield* this.pop();
        }
      }
      *lineEnd(token) {
        switch (this.type) {
          case "comma":
          case "doc-start":
          case "doc-end":
          case "flow-seq-end":
          case "flow-map-end":
          case "map-value-ind":
            yield* this.pop();
            yield* this.step();
            break;
          case "newline":
            this.onKeyLine = false;
          // fallthrough
          case "space":
          case "comment":
          default:
            if (token.end)
              token.end.push(this.sourceToken);
            else
              token.end = [this.sourceToken];
            if (this.type === "newline")
              yield* this.pop();
        }
      }
    };
    exports2.Parser = Parser;
  }
});

// ../../node_modules/yaml/dist/public-api.js
var require_public_api = __commonJS({
  "../../node_modules/yaml/dist/public-api.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var composer = require_composer();
    var Document = require_Document();
    var errors = require_errors();
    var log = require_log();
    var identity = require_identity();
    var lineCounter = require_line_counter();
    var parser = require_parser();
    function parseOptions(options) {
      const prettyErrors = options.prettyErrors !== false;
      const lineCounter$1 = options.lineCounter || prettyErrors && new lineCounter.LineCounter() || null;
      return { lineCounter: lineCounter$1, prettyErrors };
    }
    function parseAllDocuments(source, options = {}) {
      const { lineCounter: lineCounter2, prettyErrors } = parseOptions(options);
      const parser$1 = new parser.Parser(lineCounter2?.addNewLine);
      const composer$1 = new composer.Composer(options);
      const docs = Array.from(composer$1.compose(parser$1.parse(source)));
      if (prettyErrors && lineCounter2)
        for (const doc of docs) {
          doc.errors.forEach(errors.prettifyError(source, lineCounter2));
          doc.warnings.forEach(errors.prettifyError(source, lineCounter2));
        }
      if (docs.length > 0)
        return docs;
      return Object.assign([], { empty: true }, composer$1.streamInfo());
    }
    function parseDocument(source, options = {}) {
      const { lineCounter: lineCounter2, prettyErrors } = parseOptions(options);
      const parser$1 = new parser.Parser(lineCounter2?.addNewLine);
      const composer$1 = new composer.Composer(options);
      let doc = null;
      for (const _doc of composer$1.compose(parser$1.parse(source), true, source.length)) {
        if (!doc)
          doc = _doc;
        else if (doc.options.logLevel !== "silent") {
          doc.errors.push(new errors.YAMLParseError(_doc.range.slice(0, 2), "MULTIPLE_DOCS", "Source contains multiple documents; please use YAML.parseAllDocuments()"));
          break;
        }
      }
      if (prettyErrors && lineCounter2) {
        doc.errors.forEach(errors.prettifyError(source, lineCounter2));
        doc.warnings.forEach(errors.prettifyError(source, lineCounter2));
      }
      return doc;
    }
    function parse(src, reviver, options) {
      let _reviver = void 0;
      if (typeof reviver === "function") {
        _reviver = reviver;
      } else if (options === void 0 && reviver && typeof reviver === "object") {
        options = reviver;
      }
      const doc = parseDocument(src, options);
      if (!doc)
        return null;
      doc.warnings.forEach((warning) => log.warn(doc.options.logLevel, warning));
      if (doc.errors.length > 0) {
        if (doc.options.logLevel !== "silent")
          throw doc.errors[0];
        else
          doc.errors = [];
      }
      return doc.toJS(Object.assign({ reviver: _reviver }, options));
    }
    function stringify(value, replacer, options) {
      let _replacer = null;
      if (typeof replacer === "function" || Array.isArray(replacer)) {
        _replacer = replacer;
      } else if (options === void 0 && replacer) {
        options = replacer;
      }
      if (typeof options === "string")
        options = options.length;
      if (typeof options === "number") {
        const indent = Math.round(options);
        options = indent < 1 ? void 0 : indent > 8 ? { indent: 8 } : { indent };
      }
      if (value === void 0) {
        const { keepUndefined } = options ?? replacer ?? {};
        if (!keepUndefined)
          return void 0;
      }
      if (identity.isDocument(value) && !_replacer)
        return value.toString(options);
      return new Document.Document(value, _replacer, options).toString(options);
    }
    exports2.parse = parse;
    exports2.parseAllDocuments = parseAllDocuments;
    exports2.parseDocument = parseDocument;
    exports2.stringify = stringify;
  }
});

// ../../node_modules/yaml/dist/index.js
var require_dist = __commonJS({
  "../../node_modules/yaml/dist/index.js"(exports2) {
    "use strict";
    init_cjs_shims();
    var composer = require_composer();
    var Document = require_Document();
    var Schema = require_Schema();
    var errors = require_errors();
    var Alias = require_Alias();
    var identity = require_identity();
    var Pair = require_Pair();
    var Scalar = require_Scalar();
    var YAMLMap = require_YAMLMap();
    var YAMLSeq = require_YAMLSeq();
    var cst = require_cst();
    var lexer = require_lexer();
    var lineCounter = require_line_counter();
    var parser = require_parser();
    var publicApi = require_public_api();
    var visit = require_visit();
    exports2.Composer = composer.Composer;
    exports2.Document = Document.Document;
    exports2.Schema = Schema.Schema;
    exports2.YAMLError = errors.YAMLError;
    exports2.YAMLParseError = errors.YAMLParseError;
    exports2.YAMLWarning = errors.YAMLWarning;
    exports2.Alias = Alias.Alias;
    exports2.isAlias = identity.isAlias;
    exports2.isCollection = identity.isCollection;
    exports2.isDocument = identity.isDocument;
    exports2.isMap = identity.isMap;
    exports2.isNode = identity.isNode;
    exports2.isPair = identity.isPair;
    exports2.isScalar = identity.isScalar;
    exports2.isSeq = identity.isSeq;
    exports2.Pair = Pair.Pair;
    exports2.Scalar = Scalar.Scalar;
    exports2.YAMLMap = YAMLMap.YAMLMap;
    exports2.YAMLSeq = YAMLSeq.YAMLSeq;
    exports2.CST = cst;
    exports2.Lexer = lexer.Lexer;
    exports2.LineCounter = lineCounter.LineCounter;
    exports2.Parser = parser.Parser;
    exports2.parse = publicApi.parse;
    exports2.parseAllDocuments = publicApi.parseAllDocuments;
    exports2.parseDocument = publicApi.parseDocument;
    exports2.stringify = publicApi.stringify;
    exports2.visit = visit.visit;
    exports2.visitAsync = visit.visitAsync;
  }
});

// ../../node_modules/jiti/dist/jiti.cjs
var require_jiti = __commonJS({
  "../../node_modules/jiti/dist/jiti.cjs"(exports2, module2) {
    "use strict";
    init_cjs_shims();
    (() => {
      var e = { "./node_modules/.pnpm/mlly@1.8.2/node_modules/mlly/dist lazy recursive"(e2) {
        function webpackEmptyAsyncContext(e3) {
          return Promise.resolve().then(function() {
            var t2 = new Error("Cannot find module '" + e3 + "'");
            throw t2.code = "MODULE_NOT_FOUND", t2;
          });
        }
        webpackEmptyAsyncContext.keys = () => [], webpackEmptyAsyncContext.resolve = webpackEmptyAsyncContext, webpackEmptyAsyncContext.id = "./node_modules/.pnpm/mlly@1.8.2/node_modules/mlly/dist lazy recursive", e2.exports = webpackEmptyAsyncContext;
      }, fs(e2) {
        "use strict";
        e2.exports = require("fs");
      }, "node:fs"(e2) {
        "use strict";
        e2.exports = require("fs");
      }, "node:module"(e2) {
        "use strict";
        e2.exports = require("module");
      }, "node:path"(e2) {
        "use strict";
        e2.exports = require("path");
      }, os(e2) {
        "use strict";
        e2.exports = require("os");
      }, path(e2) {
        "use strict";
        e2.exports = require("path");
      }, "./node_modules/.pnpm/get-tsconfig@4.14.0/node_modules/get-tsconfig/dist/index.cjs"(e2, t2, i2) {
        "use strict";
        var n = Object.defineProperty, r = (e3, t3) => n(e3, "name", { value: t3, configurable: true }), a = i2("node:path"), c = i2("node:fs"), l = i2("node:module"), y = i2("./node_modules/.pnpm/resolve-pkg-maps@1.0.0/node_modules/resolve-pkg-maps/dist/index.cjs"), E = i2("fs"), w = i2("os"), C = i2("path");
        function h(e3) {
          return e3.startsWith("\\\\?\\") ? e3 : e3.replace(/\\/g, "/");
        }
        r(h, "slash");
        const S = r((e3) => {
          const t3 = c[e3];
          return (i3, ...n2) => {
            const a2 = `${e3}:${n2.join(":")}`;
            let l2 = null == i3 ? void 0 : i3.get(a2);
            return void 0 === l2 && (l2 = Reflect.apply(t3, c, n2), null == i3 || i3.set(a2, l2)), l2;
          };
        }, "cacheFs"), I = S("existsSync"), N = S("readFileSync"), O = S("statSync"), j = r((e3, t3, i3) => {
          for (; ; ) {
            const n2 = a.posix.join(e3, t3);
            if (I(i3, n2)) return n2;
            const c2 = a.dirname(e3);
            if (c2 === e3) return;
            e3 = c2;
          }
        }, "findUp"), F = /^\.{1,2}(\/.*)?$/, B = r((e3) => {
          const t3 = h(e3);
          return F.test(t3) ? t3 : `./${t3}`;
        }, "normalizeRelativePath");
        function Ne(e3, t3 = false) {
          const i3 = e3.length;
          let n2 = 0, a2 = "", c2 = 0, l2 = 16, y2 = 0, E2 = 0, w2 = 0, C2 = 0, S2 = 0;
          function _(t4, i4) {
            let a3 = 0, c3 = 0;
            for (; a3 < t4; ) {
              let t5 = e3.charCodeAt(n2);
              if (t5 >= 48 && t5 <= 57) c3 = 16 * c3 + t5 - 48;
              else if (t5 >= 65 && t5 <= 70) c3 = 16 * c3 + t5 - 65 + 10;
              else {
                if (!(t5 >= 97 && t5 <= 102)) break;
                c3 = 16 * c3 + t5 - 97 + 10;
              }
              n2++, a3++;
            }
            return a3 < t4 && (c3 = -1), c3;
          }
          function b(e4) {
            n2 = e4, a2 = "", c2 = 0, l2 = 16, S2 = 0;
          }
          function p() {
            let t4 = n2;
            if (48 === e3.charCodeAt(n2)) n2++;
            else for (n2++; n2 < e3.length && R(e3.charCodeAt(n2)); ) n2++;
            if (n2 < e3.length && 46 === e3.charCodeAt(n2)) {
              if (n2++, !(n2 < e3.length && R(e3.charCodeAt(n2)))) return S2 = 3, e3.substring(t4, n2);
              for (n2++; n2 < e3.length && R(e3.charCodeAt(n2)); ) n2++;
            }
            let i4 = n2;
            if (n2 < e3.length && (69 === e3.charCodeAt(n2) || 101 === e3.charCodeAt(n2))) if (n2++, (n2 < e3.length && 43 === e3.charCodeAt(n2) || 45 === e3.charCodeAt(n2)) && n2++, n2 < e3.length && R(e3.charCodeAt(n2))) {
              for (n2++; n2 < e3.length && R(e3.charCodeAt(n2)); ) n2++;
              i4 = n2;
            } else S2 = 3;
            return e3.substring(t4, i4);
          }
          function L() {
            let t4 = "", a3 = n2;
            for (; ; ) {
              if (n2 >= i3) {
                t4 += e3.substring(a3, n2), S2 = 2;
                break;
              }
              const c3 = e3.charCodeAt(n2);
              if (34 === c3) {
                t4 += e3.substring(a3, n2), n2++;
                break;
              }
              if (92 !== c3) {
                if (c3 >= 0 && c3 <= 31) {
                  if (M(c3)) {
                    t4 += e3.substring(a3, n2), S2 = 2;
                    break;
                  }
                  S2 = 6;
                }
                n2++;
              } else {
                if (t4 += e3.substring(a3, n2), n2++, n2 >= i3) {
                  S2 = 2;
                  break;
                }
                switch (e3.charCodeAt(n2++)) {
                  case 34:
                    t4 += '"';
                    break;
                  case 92:
                    t4 += "\\";
                    break;
                  case 47:
                    t4 += "/";
                    break;
                  case 98:
                    t4 += "\b";
                    break;
                  case 102:
                    t4 += "\f";
                    break;
                  case 110:
                    t4 += "\n";
                    break;
                  case 114:
                    t4 += "\r";
                    break;
                  case 116:
                    t4 += "	";
                    break;
                  case 117:
                    const e4 = _(4);
                    e4 >= 0 ? t4 += String.fromCharCode(e4) : S2 = 4;
                    break;
                  default:
                    S2 = 5;
                }
                a3 = n2;
              }
            }
            return t4;
          }
          function A() {
            if (a2 = "", S2 = 0, c2 = n2, E2 = y2, C2 = w2, n2 >= i3) return c2 = i3, l2 = 17;
            let t4 = e3.charCodeAt(n2);
            if (ee(t4)) {
              do {
                n2++, a2 += String.fromCharCode(t4), t4 = e3.charCodeAt(n2);
              } while (ee(t4));
              return l2 = 15;
            }
            if (M(t4)) return n2++, a2 += String.fromCharCode(t4), 13 === t4 && 10 === e3.charCodeAt(n2) && (n2++, a2 += "\n"), y2++, w2 = n2, l2 = 14;
            switch (t4) {
              case 123:
                return n2++, l2 = 1;
              case 125:
                return n2++, l2 = 2;
              case 91:
                return n2++, l2 = 3;
              case 93:
                return n2++, l2 = 4;
              case 58:
                return n2++, l2 = 6;
              case 44:
                return n2++, l2 = 5;
              case 34:
                return n2++, a2 = L(), l2 = 10;
              case 47:
                const E3 = n2 - 1;
                if (47 === e3.charCodeAt(n2 + 1)) {
                  for (n2 += 2; n2 < i3 && !M(e3.charCodeAt(n2)); ) n2++;
                  return a2 = e3.substring(E3, n2), l2 = 12;
                }
                if (42 === e3.charCodeAt(n2 + 1)) {
                  n2 += 2;
                  const t5 = i3 - 1;
                  let c3 = false;
                  for (; n2 < t5; ) {
                    const t6 = e3.charCodeAt(n2);
                    if (42 === t6 && 47 === e3.charCodeAt(n2 + 1)) {
                      n2 += 2, c3 = true;
                      break;
                    }
                    n2++, M(t6) && (13 === t6 && 10 === e3.charCodeAt(n2) && n2++, y2++, w2 = n2);
                  }
                  return c3 || (n2++, S2 = 1), a2 = e3.substring(E3, n2), l2 = 13;
                }
                return a2 += String.fromCharCode(t4), n2++, l2 = 16;
              case 45:
                if (a2 += String.fromCharCode(t4), n2++, n2 === i3 || !R(e3.charCodeAt(n2))) return l2 = 16;
              case 48:
              case 49:
              case 50:
              case 51:
              case 52:
              case 53:
              case 54:
              case 55:
              case 56:
              case 57:
                return a2 += p(), l2 = 11;
              default:
                for (; n2 < i3 && D(t4); ) n2++, t4 = e3.charCodeAt(n2);
                if (c2 !== n2) {
                  switch (a2 = e3.substring(c2, n2), a2) {
                    case "true":
                      return l2 = 8;
                    case "false":
                      return l2 = 9;
                    case "null":
                      return l2 = 7;
                  }
                  return l2 = 16;
                }
                return a2 += String.fromCharCode(t4), n2++, l2 = 16;
            }
          }
          function D(e4) {
            if (ee(e4) || M(e4)) return false;
            switch (e4) {
              case 125:
              case 93:
              case 123:
              case 91:
              case 34:
              case 58:
              case 44:
              case 47:
                return false;
            }
            return true;
          }
          function x() {
            let e4;
            do {
              e4 = A();
            } while (e4 >= 12 && e4 <= 15);
            return e4;
          }
          return r(_, "scanHexDigits"), r(b, "setPosition"), r(p, "scanNumber"), r(L, "scanString"), r(A, "scanNext"), r(D, "isUnknownContentCharacter"), r(x, "scanNextNonTrivia"), { setPosition: b, getPosition: r(() => n2, "getPosition"), scan: t3 ? x : A, getToken: r(() => l2, "getToken"), getTokenValue: r(() => a2, "getTokenValue"), getTokenOffset: r(() => c2, "getTokenOffset"), getTokenLength: r(() => n2 - c2, "getTokenLength"), getTokenStartLine: r(() => E2, "getTokenStartLine"), getTokenStartCharacter: r(() => c2 - C2, "getTokenStartCharacter"), getTokenError: r(() => S2, "getTokenError") };
        }
        function ee(e3) {
          return 32 === e3 || 9 === e3;
        }
        function M(e3) {
          return 10 === e3 || 13 === e3;
        }
        function R(e3) {
          return e3 >= 48 && e3 <= 57;
        }
        var $, q;
        r(Ne, "createScanner"), r(ee, "isWhiteSpace"), r(M, "isLineBreak"), r(R, "isDigit"), (q = $ || ($ = {}))[q.lineFeed = 10] = "lineFeed", q[q.carriageReturn = 13] = "carriageReturn", q[q.space = 32] = "space", q[q._0 = 48] = "_0", q[q._1 = 49] = "_1", q[q._2 = 50] = "_2", q[q._3 = 51] = "_3", q[q._4 = 52] = "_4", q[q._5 = 53] = "_5", q[q._6 = 54] = "_6", q[q._7 = 55] = "_7", q[q._8 = 56] = "_8", q[q._9 = 57] = "_9", q[q.a = 97] = "a", q[q.b = 98] = "b", q[q.c = 99] = "c", q[q.d = 100] = "d", q[q.e = 101] = "e", q[q.f = 102] = "f", q[q.g = 103] = "g", q[q.h = 104] = "h", q[q.i = 105] = "i", q[q.j = 106] = "j", q[q.k = 107] = "k", q[q.l = 108] = "l", q[q.m = 109] = "m", q[q.n = 110] = "n", q[q.o = 111] = "o", q[q.p = 112] = "p", q[q.q = 113] = "q", q[q.r = 114] = "r", q[q.s = 115] = "s", q[q.t = 116] = "t", q[q.u = 117] = "u", q[q.v = 118] = "v", q[q.w = 119] = "w", q[q.x = 120] = "x", q[q.y = 121] = "y", q[q.z = 122] = "z", q[q.A = 65] = "A", q[q.B = 66] = "B", q[q.C = 67] = "C", q[q.D = 68] = "D", q[q.E = 69] = "E", q[q.F = 70] = "F", q[q.G = 71] = "G", q[q.H = 72] = "H", q[q.I = 73] = "I", q[q.J = 74] = "J", q[q.K = 75] = "K", q[q.L = 76] = "L", q[q.M = 77] = "M", q[q.N = 78] = "N", q[q.O = 79] = "O", q[q.P = 80] = "P", q[q.Q = 81] = "Q", q[q.R = 82] = "R", q[q.S = 83] = "S", q[q.T = 84] = "T", q[q.U = 85] = "U", q[q.V = 86] = "V", q[q.W = 87] = "W", q[q.X = 88] = "X", q[q.Y = 89] = "Y", q[q.Z = 90] = "Z", q[q.asterisk = 42] = "asterisk", q[q.backslash = 92] = "backslash", q[q.closeBrace = 125] = "closeBrace", q[q.closeBracket = 93] = "closeBracket", q[q.colon = 58] = "colon", q[q.comma = 44] = "comma", q[q.dot = 46] = "dot", q[q.doubleQuote = 34] = "doubleQuote", q[q.minus = 45] = "minus", q[q.openBrace = 123] = "openBrace", q[q.openBracket = 91] = "openBracket", q[q.plus = 43] = "plus", q[q.slash = 47] = "slash", q[q.formFeed = 12] = "formFeed", q[q.tab = 9] = "tab", new Array(20).fill(0).map((e3, t3) => " ".repeat(t3));
        const W = 200;
        var K, H, Y;
        function Pe(e3, t3 = [], i3 = K.DEFAULT) {
          let n2 = null, a2 = [];
          const c2 = [];
          function o(e4) {
            Array.isArray(a2) ? a2.push(e4) : null !== n2 && (a2[n2] = e4);
          }
          return r(o, "onValue"), We(e3, { onObjectBegin: r(() => {
            const e4 = {};
            o(e4), c2.push(a2), a2 = e4, n2 = null;
          }, "onObjectBegin"), onObjectProperty: r((e4) => {
            n2 = e4;
          }, "onObjectProperty"), onObjectEnd: r(() => {
            a2 = c2.pop();
          }, "onObjectEnd"), onArrayBegin: r(() => {
            const e4 = [];
            o(e4), c2.push(a2), a2 = e4, n2 = null;
          }, "onArrayBegin"), onArrayEnd: r(() => {
            a2 = c2.pop();
          }, "onArrayEnd"), onLiteralValue: o, onError: r((e4, i4, n3) => {
            t3.push({ error: e4, offset: i4, length: n3 });
          }, "onError") }, i3), a2[0];
        }
        function We(e3, t3, i3 = K.DEFAULT) {
          const n2 = Ne(e3, false), a2 = [];
          let c2 = 0;
          function o(e4) {
            return e4 ? () => 0 === c2 && e4(n2.getTokenOffset(), n2.getTokenLength(), n2.getTokenStartLine(), n2.getTokenStartCharacter()) : () => true;
          }
          function f(e4) {
            return e4 ? (t4) => 0 === c2 && e4(t4, n2.getTokenOffset(), n2.getTokenLength(), n2.getTokenStartLine(), n2.getTokenStartCharacter()) : () => true;
          }
          function u(e4) {
            return e4 ? (t4) => 0 === c2 && e4(t4, n2.getTokenOffset(), n2.getTokenLength(), n2.getTokenStartLine(), n2.getTokenStartCharacter(), () => a2.slice()) : () => true;
          }
          function g(e4) {
            return e4 ? () => {
              c2 > 0 ? c2++ : false === e4(n2.getTokenOffset(), n2.getTokenLength(), n2.getTokenStartLine(), n2.getTokenStartCharacter(), () => a2.slice()) && (c2 = 1);
            } : () => true;
          }
          function m(e4) {
            return e4 ? () => {
              c2 > 0 && c2--, 0 === c2 && e4(n2.getTokenOffset(), n2.getTokenLength(), n2.getTokenStartLine(), n2.getTokenStartCharacter());
            } : () => true;
          }
          r(o, "toNoArgVisit"), r(f, "toOneArgVisit"), r(u, "toOneArgVisitWithPath"), r(g, "toBeginVisit"), r(m, "toEndVisit");
          const l2 = g(t3.onObjectBegin), y2 = u(t3.onObjectProperty), E2 = m(t3.onObjectEnd), w2 = g(t3.onArrayBegin), C2 = m(t3.onArrayEnd), S2 = u(t3.onLiteralValue), I2 = f(t3.onSeparator), N2 = o(t3.onComment), O2 = f(t3.onError), j2 = i3 && i3.disallowComments, F2 = i3 && i3.allowTrailingComma;
          function T() {
            for (; ; ) {
              const e4 = n2.scan();
              switch (n2.getTokenError()) {
                case 4:
                  k(14);
                  break;
                case 5:
                  k(15);
                  break;
                case 3:
                  k(13);
                  break;
                case 1:
                  j2 || k(11);
                  break;
                case 2:
                  k(12);
                  break;
                case 6:
                  k(16);
              }
              switch (e4) {
                case 12:
                case 13:
                  j2 ? k(10) : N2();
                  break;
                case 16:
                  k(1);
                  break;
                case 15:
                case 14:
                  break;
                default:
                  return e4;
              }
            }
          }
          function k(e4, t4 = [], i4 = []) {
            if (O2(e4), t4.length + i4.length > 0) {
              let e5 = n2.getToken();
              for (; 17 !== e5; ) {
                if (-1 !== t4.indexOf(e5)) {
                  T();
                  break;
                }
                if (-1 !== i4.indexOf(e5)) break;
                e5 = T();
              }
            }
          }
          function P(e4) {
            const t4 = n2.getTokenValue();
            return e4 ? S2(t4) : (y2(t4), a2.push(t4)), T(), true;
          }
          function J() {
            switch (n2.getToken()) {
              case 11:
                const e4 = n2.getTokenValue();
                let t4 = Number(e4);
                isNaN(t4) && (k(2), t4 = 0), S2(t4);
                break;
              case 7:
                S2(null);
                break;
              case 8:
                S2(true);
                break;
              case 9:
                S2(false);
                break;
              default:
                return false;
            }
            return T(), true;
          }
          function V() {
            return 10 !== n2.getToken() ? (k(3, [], [2, 5]), false) : (P(false), 6 === n2.getToken() ? (I2(":"), T(), U() || k(4, [], [2, 5])) : k(5, [], [2, 5]), a2.pop(), true);
          }
          function z() {
            l2(), T();
            let e4 = false;
            for (; 2 !== n2.getToken() && 17 !== n2.getToken(); ) {
              if (5 === n2.getToken()) {
                if (e4 || k(4, [], []), I2(","), T(), 2 === n2.getToken() && F2) break;
              } else e4 && k(6, [], []);
              V() || k(4, [], [2, 5]), e4 = true;
            }
            return E2(), 2 !== n2.getToken() ? k(7, [2], []) : T(), true;
          }
          function G() {
            w2(), T();
            let e4 = true, t4 = false;
            for (; 4 !== n2.getToken() && 17 !== n2.getToken(); ) {
              if (5 === n2.getToken()) {
                if (t4 || k(4, [], []), I2(","), T(), 4 === n2.getToken() && F2) break;
              } else t4 && k(6, [], []);
              e4 ? (a2.push(0), e4 = false) : a2[a2.length - 1]++, U() || k(4, [], [4, 5]), t4 = true;
            }
            return C2(), e4 || a2.pop(), 4 !== n2.getToken() ? k(8, [4], []) : T(), true;
          }
          function U() {
            switch (n2.getToken()) {
              case 3:
                return G();
              case 1:
                return z();
              case 10:
                return P(true);
              default:
                return J();
            }
          }
          return r(T, "scanNext"), r(k, "handleError"), r(P, "parseString"), r(J, "parseLiteral"), r(V, "parseProperty"), r(z, "parseObject"), r(G, "parseArray"), r(U, "parseValue"), T(), 17 === n2.getToken() ? !!i3.allowEmptyContent || (k(4, [], []), false) : U() ? (17 !== n2.getToken() && k(9, [], []), true) : (k(4, [], []), false);
        }
        new Array(W).fill(0).map((e3, t3) => "\n" + " ".repeat(t3)), new Array(W).fill(0).map((e3, t3) => "\r" + " ".repeat(t3)), new Array(W).fill(0).map((e3, t3) => "\r\n" + " ".repeat(t3)), new Array(W).fill(0).map((e3, t3) => "\n" + "	".repeat(t3)), new Array(W).fill(0).map((e3, t3) => "\r" + "	".repeat(t3)), new Array(W).fill(0).map((e3, t3) => "\r\n" + "	".repeat(t3)), (function(e3) {
          e3.DEFAULT = { allowTrailingComma: false };
        })(K || (K = {})), r(Pe, "parse$1"), r(We, "visit"), (function(e3) {
          e3[e3.None = 0] = "None", e3[e3.UnexpectedEndOfComment = 1] = "UnexpectedEndOfComment", e3[e3.UnexpectedEndOfString = 2] = "UnexpectedEndOfString", e3[e3.UnexpectedEndOfNumber = 3] = "UnexpectedEndOfNumber", e3[e3.InvalidUnicode = 4] = "InvalidUnicode", e3[e3.InvalidEscapeCharacter = 5] = "InvalidEscapeCharacter", e3[e3.InvalidCharacter = 6] = "InvalidCharacter";
        })(H || (H = {})), (function(e3) {
          e3[e3.OpenBraceToken = 1] = "OpenBraceToken", e3[e3.CloseBraceToken = 2] = "CloseBraceToken", e3[e3.OpenBracketToken = 3] = "OpenBracketToken", e3[e3.CloseBracketToken = 4] = "CloseBracketToken", e3[e3.CommaToken = 5] = "CommaToken", e3[e3.ColonToken = 6] = "ColonToken", e3[e3.NullKeyword = 7] = "NullKeyword", e3[e3.TrueKeyword = 8] = "TrueKeyword", e3[e3.FalseKeyword = 9] = "FalseKeyword", e3[e3.StringLiteral = 10] = "StringLiteral", e3[e3.NumericLiteral = 11] = "NumericLiteral", e3[e3.LineCommentTrivia = 12] = "LineCommentTrivia", e3[e3.BlockCommentTrivia = 13] = "BlockCommentTrivia", e3[e3.LineBreakTrivia = 14] = "LineBreakTrivia", e3[e3.Trivia = 15] = "Trivia", e3[e3.Unknown = 16] = "Unknown", e3[e3.EOF = 17] = "EOF";
        })(Y || (Y = {}));
        const Q = Pe;
        var Z;
        !(function(e3) {
          e3[e3.InvalidSymbol = 1] = "InvalidSymbol", e3[e3.InvalidNumberFormat = 2] = "InvalidNumberFormat", e3[e3.PropertyNameExpected = 3] = "PropertyNameExpected", e3[e3.ValueExpected = 4] = "ValueExpected", e3[e3.ColonExpected = 5] = "ColonExpected", e3[e3.CommaExpected = 6] = "CommaExpected", e3[e3.CloseBraceExpected = 7] = "CloseBraceExpected", e3[e3.CloseBracketExpected = 8] = "CloseBracketExpected", e3[e3.EndOfFileExpected = 9] = "EndOfFileExpected", e3[e3.InvalidCommentToken = 10] = "InvalidCommentToken", e3[e3.UnexpectedEndOfComment = 11] = "UnexpectedEndOfComment", e3[e3.UnexpectedEndOfString = 12] = "UnexpectedEndOfString", e3[e3.UnexpectedEndOfNumber = 13] = "UnexpectedEndOfNumber", e3[e3.InvalidUnicode = 14] = "InvalidUnicode", e3[e3.InvalidEscapeCharacter = 15] = "InvalidEscapeCharacter", e3[e3.InvalidCharacter = 16] = "InvalidCharacter";
        })(Z || (Z = {}));
        const X = r((e3, t3) => Q(N(t3, e3, "utf8")), "readJsonc"), te = /* @__PURE__ */ Symbol("implicitBaseUrl"), ie = "${configDir}", se = r(() => {
          const { findPnpApi: e3 } = l;
          return e3 && e3(process.cwd());
        }, "getPnpApi"), re = r((e3, t3, i3, n2) => {
          const c2 = `resolveFromPackageJsonPath:${e3}:${t3}:${i3}`;
          if (null != n2 && n2.has(c2)) return n2.get(c2);
          const l2 = X(e3, n2);
          if (!l2) return;
          let E2 = t3 || "tsconfig.json";
          if (!i3 && l2.exports) try {
            const [e4] = y.resolveExports(l2.exports, t3, ["require", "types"]);
            E2 = e4;
          } catch {
            return false;
          }
          else !t3 && l2.tsconfig && (E2 = l2.tsconfig);
          return E2 = a.join(e3, "..", E2), null == n2 || n2.set(c2, E2), E2;
        }, "resolveFromPackageJsonPath"), ne = "package.json", ae = "tsconfig.json", oe = r((e3, t3, i3) => {
          let n2 = e3;
          if (".." === e3 && (n2 = a.join(n2, ae)), "." === e3[0] && (n2 = a.resolve(t3, n2)), a.isAbsolute(n2)) {
            if (I(i3, n2)) {
              if (O(i3, n2).isFile()) return n2;
            } else if (!n2.endsWith(".json")) {
              const e4 = `${n2}.json`;
              if (I(i3, e4)) return e4;
            }
            return;
          }
          const [c2, ...l2] = e3.split("/"), y2 = "@" === c2[0] ? `${c2}/${l2.shift()}` : c2, E2 = l2.join("/"), w2 = se();
          if (w2) {
            const { resolveRequest: n3 } = w2;
            try {
              if (y2 === e3) {
                const e4 = n3(a.join(y2, ne), t3);
                if (e4) {
                  const t4 = re(e4, E2, false, i3);
                  if (t4 && I(i3, t4)) return t4;
                }
              } else {
                let i4;
                try {
                  i4 = n3(e3, t3, { extensions: [".json"] });
                } catch {
                  i4 = n3(a.join(e3, ae), t3);
                }
                if (i4) return i4;
              }
            } catch {
            }
          }
          const C2 = j(a.resolve(t3), a.join("node_modules", y2), i3);
          if (!C2 || !O(i3, C2).isDirectory()) return;
          const S2 = a.join(C2, ne);
          if (I(i3, S2)) {
            const e4 = re(S2, E2, false, i3);
            if (false === e4) return;
            if (e4 && I(i3, e4) && O(i3, e4).isFile()) return e4;
          }
          const N2 = a.join(C2, E2), F2 = N2.endsWith(".json");
          if (!F2) {
            const e4 = `${N2}.json`;
            if (I(i3, e4)) return e4;
          }
          if (I(i3, N2)) {
            if (O(i3, N2).isDirectory()) {
              const e4 = a.join(N2, ne);
              if (I(i3, e4)) {
                const t5 = re(e4, "", true, i3);
                if (t5 && I(i3, t5)) return t5;
              }
              const t4 = a.join(N2, ae);
              if (I(i3, t4)) return t4;
            } else if (F2) return N2;
          }
        }, "resolveExtendsPath"), ce = r((e3, t3) => B(a.relative(e3, t3)), "pathRelative"), he = ["files", "include", "exclude"], le = r((e3, t3, i3) => {
          const n2 = a.join(t3, i3);
          return h(a.relative(e3, n2)) || "./";
        }, "resolveAndRelativize"), pe = r((e3, t3, i3) => {
          const n2 = a.relative(e3, t3);
          if (!n2) return i3;
          return h(`${n2}/${i3.startsWith("./") ? i3.slice(2) : i3}`);
        }, "prefixPattern"), ue = r((e3, t3, i3, n2) => {
          const c2 = oe(e3, t3, n2);
          if (!c2) throw new Error(`File '${e3}' not found.`);
          if (i3.has(c2)) throw new Error(`Circularity detected while resolving configuration: ${c2}`);
          i3.add(c2);
          const l2 = a.dirname(c2), y2 = fe(c2, n2, i3);
          delete y2.references;
          const { compilerOptions: E2 } = y2;
          if (E2) {
            const { baseUrl: e4 } = E2;
            e4 && !e4.startsWith(ie) && (E2.baseUrl = le(t3, l2, e4));
            const { outDir: i4 } = E2;
            i4 && !i4.startsWith(ie) && (E2.outDir = le(t3, l2, i4));
            const { declarationDir: n3 } = E2;
            n3 && !n3.startsWith(ie) && (E2.declarationDir = le(t3, l2, n3));
            const { rootDir: a2 } = E2;
            a2 && !a2.startsWith(ie) && (E2.rootDir = le(t3, l2, a2));
            const { rootDirs: c3 } = E2;
            c3 && (E2.rootDirs = c3.map((e5) => e5.startsWith(ie) ? e5 : le(t3, l2, e5)));
            const { typeRoots: y3 } = E2;
            y3 && (E2.typeRoots = y3.map((e5) => e5.startsWith(ie) ? e5 : le(t3, l2, e5)));
          }
          for (const e4 of he) {
            const i4 = y2[e4];
            i4 && (y2[e4] = i4.map((e5) => e5.startsWith(ie) ? e5 : pe(t3, l2, e5)));
          }
          return y2;
        }, "resolveExtends"), de = ["outDir", "declarationDir"], fe = r((e3, t3, i3 = /* @__PURE__ */ new Set()) => {
          let n2;
          try {
            n2 = X(e3, t3) || {};
          } catch {
            throw new Error(`Cannot resolve tsconfig at path: ${e3}`);
          }
          if ("object" != typeof n2) throw new SyntaxError(`Failed to parse tsconfig at: ${e3}`);
          const c2 = a.dirname(e3);
          if (n2.compilerOptions) {
            const { compilerOptions: e4 } = n2;
            e4.paths && !e4.baseUrl && (e4[te] = c2);
          }
          if (n2.extends) {
            const e4 = Array.isArray(n2.extends) ? n2.extends : [n2.extends];
            delete n2.extends;
            for (const a2 of e4.reverse()) {
              const e5 = ue(a2, c2, new Set(i3), t3), l2 = { ...e5, ...n2, compilerOptions: { ...e5.compilerOptions, ...n2.compilerOptions } };
              e5.watchOptions && (l2.watchOptions = { ...e5.watchOptions, ...n2.watchOptions }), n2 = l2;
            }
          }
          if (n2.compilerOptions) {
            const { compilerOptions: e4 } = n2, t4 = ["baseUrl", "rootDir"];
            for (const i4 of t4) {
              const t5 = e4[i4];
              if (t5 && !t5.startsWith(ie)) {
                const n3 = a.resolve(c2, t5), l2 = ce(c2, n3);
                e4[i4] = l2;
              }
            }
            for (const t5 of de) {
              let i4 = e4[t5];
              i4 && (Array.isArray(n2.exclude) || (n2.exclude = de.map((t6) => e4[t6]).filter(Boolean)), i4.startsWith(ie) || (i4 = B(i4)), e4[t5] = i4);
            }
          } else n2.compilerOptions = {};
          if (n2.include && (n2.include = n2.include.map(h)), n2.files && (n2.files = n2.files.map((e4) => e4.startsWith(ie) ? e4 : B(e4))), n2.watchOptions) {
            const { watchOptions: e4 } = n2;
            e4.excludeDirectories && (e4.excludeDirectories = e4.excludeDirectories.map((e5) => h(a.resolve(c2, e5)))), e4.excludeFiles && (e4.excludeFiles = e4.excludeFiles.map((e5) => h(a.resolve(c2, e5)))), e4.watchFile && (e4.watchFile = e4.watchFile.toLowerCase()), e4.watchDirectory && (e4.watchDirectory = e4.watchDirectory.toLowerCase()), e4.fallbackPolling && (e4.fallbackPolling = e4.fallbackPolling.toLowerCase());
          }
          return n2;
        }, "_parseTsconfig"), me = r((e3, t3) => {
          if (e3.startsWith(ie)) return h(a.join(t3, e3.slice(12)));
        }, "interpolateConfigDir"), ge = ["outDir", "declarationDir", "outFile", "rootDir", "baseUrl", "tsBuildInfoFile"], xe = r((e3) => {
          if (e3.strict) {
            const t3 = ["noImplicitAny", "noImplicitThis", "strictNullChecks", "strictFunctionTypes", "strictBindCallApply", "strictPropertyInitialization", "strictBuiltinIteratorReturn", "alwaysStrict", "useUnknownInCatchVariables"];
            for (const i3 of t3) void 0 === e3[i3] && (e3[i3] = true);
          }
          if (e3.composite && (null != e3.declaration || (e3.declaration = true), null != e3.incremental || (e3.incremental = true)), e3.target) {
            let t3 = e3.target.toLowerCase();
            "es2015" === t3 && (t3 = "es6"), e3.target = t3, "esnext" === t3 && (null != e3.module || (e3.module = "es6"), null != e3.useDefineForClassFields || (e3.useDefineForClassFields = true)), ("es6" === t3 || "es2016" === t3 || "es2017" === t3 || "es2018" === t3 || "es2019" === t3 || "es2020" === t3 || "es2021" === t3 || "es2022" === t3 || "es2023" === t3 || "es2024" === t3) && (null != e3.module || (e3.module = "es6")), ("es2022" === t3 || "es2023" === t3 || "es2024" === t3) && (null != e3.useDefineForClassFields || (e3.useDefineForClassFields = true));
          }
          if (e3.module) {
            let t3 = e3.module.toLowerCase();
            if ("es2015" === t3 && (t3 = "es6"), e3.module = t3, ("es6" === t3 || "es2020" === t3 || "es2022" === t3 || "esnext" === t3 || "none" === t3 || "system" === t3 || "umd" === t3 || "amd" === t3) && (null != e3.moduleResolution || (e3.moduleResolution = "classic")), "system" === t3 && (null != e3.allowSyntheticDefaultImports || (e3.allowSyntheticDefaultImports = true)), ("node16" === t3 || "node18" === t3 || "node20" === t3 || "nodenext" === t3 || "preserve" === t3) && (null != e3.esModuleInterop || (e3.esModuleInterop = true), null != e3.allowSyntheticDefaultImports || (e3.allowSyntheticDefaultImports = true)), ("node16" === t3 || "node18" === t3 || "node20" === t3 || "nodenext" === t3) && (null != e3.moduleDetection || (e3.moduleDetection = "force")), "node16" === t3 && (null != e3.target || (e3.target = "es2022"), null != e3.moduleResolution || (e3.moduleResolution = "node16")), "node18" === t3 && (null != e3.target || (e3.target = "es2022"), null != e3.moduleResolution || (e3.moduleResolution = "node16")), "node20" === t3 && (null != e3.target || (e3.target = "es2023"), null != e3.moduleResolution || (e3.moduleResolution = "node16"), null != e3.resolveJsonModule || (e3.resolveJsonModule = true)), "nodenext" === t3 && (null != e3.target || (e3.target = "esnext"), null != e3.moduleResolution || (e3.moduleResolution = "nodenext"), null != e3.resolveJsonModule || (e3.resolveJsonModule = true)), "node16" === t3 || "node18" === t3 || "node20" === t3 || "nodenext" === t3) {
              const t4 = e3.target;
              ("es3" === t4 || "es2022" === t4 || "es2023" === t4 || "es2024" === t4 || "esnext" === t4) && (null != e3.useDefineForClassFields || (e3.useDefineForClassFields = true));
            }
            "preserve" === t3 && (null != e3.moduleResolution || (e3.moduleResolution = "bundler"));
          }
          if (e3.moduleResolution) {
            let t3 = e3.moduleResolution.toLowerCase();
            "node" === t3 && (t3 = "node10"), e3.moduleResolution = t3, ("node16" === t3 || "nodenext" === t3 || "bundler" === t3) && (null != e3.resolvePackageJsonExports || (e3.resolvePackageJsonExports = true), null != e3.resolvePackageJsonImports || (e3.resolvePackageJsonImports = true)), "bundler" === t3 && (null != e3.allowSyntheticDefaultImports || (e3.allowSyntheticDefaultImports = true), null != e3.resolveJsonModule || (e3.resolveJsonModule = true));
          }
          e3.jsx && (e3.jsx = e3.jsx.toLowerCase()), e3.moduleDetection && (e3.moduleDetection = e3.moduleDetection.toLowerCase()), e3.importsNotUsedAsValues && (e3.importsNotUsedAsValues = e3.importsNotUsedAsValues.toLowerCase()), e3.newLine && (e3.newLine = e3.newLine.toLowerCase()), e3.esModuleInterop && (null != e3.allowSyntheticDefaultImports || (e3.allowSyntheticDefaultImports = true)), e3.verbatimModuleSyntax && (null != e3.isolatedModules || (e3.isolatedModules = true), null != e3.preserveConstEnums || (e3.preserveConstEnums = true)), e3.isolatedModules && (null != e3.preserveConstEnums || (e3.preserveConstEnums = true)), e3.rewriteRelativeImportExtensions && (null != e3.allowImportingTsExtensions || (e3.allowImportingTsExtensions = true)), e3.lib && (e3.lib = e3.lib.map((e4) => e4.toLowerCase())), e3.checkJs && (null != e3.allowJs || (e3.allowJs = true));
        }, "normalizeCompilerOptions"), ve = r((e3, t3 = /* @__PURE__ */ new Map()) => {
          const i3 = a.resolve(e3), n2 = fe(i3, t3), c2 = a.dirname(i3), { compilerOptions: l2 } = n2;
          if (l2) {
            for (const e5 of ge) {
              const t4 = l2[e5];
              if (t4) {
                const i4 = me(t4, c2);
                l2[e5] = i4 ? ce(c2, i4) : t4;
              }
            }
            for (const e5 of ["rootDirs", "typeRoots"]) {
              const t4 = l2[e5];
              t4 && (l2[e5] = t4.map((e6) => {
                const t5 = me(e6, c2);
                return t5 ? ce(c2, t5) : B(e6);
              }));
            }
            const { paths: e4 } = l2;
            if (e4) for (const t4 of Object.keys(e4)) e4[t4] = e4[t4].map((e5) => {
              var t5;
              return null != (t5 = me(e5, c2)) ? t5 : e5;
            });
            xe(l2);
          }
          for (const e4 of he) {
            const t4 = n2[e4];
            t4 && (n2[e4] = t4.map((e5) => {
              var t5;
              return null != (t5 = me(e5, c2)) ? t5 : e5;
            }));
          }
          return n2;
        }, "parseTsconfig");
        var ye = Object.defineProperty, _e = r((e3, t3) => ye(e3, "name", { value: t3, configurable: true }), "s");
        const Ee = _e((e3) => {
          let t3 = "";
          for (let i3 = 0; i3 < e3.length; i3 += 1) {
            const n2 = e3[i3], a2 = n2.toUpperCase();
            t3 += n2 === a2 ? n2.toLowerCase() : a2;
          }
          return t3;
        }, "invertCase"), be = /* @__PURE__ */ new Map(), ke = _e((e3, t3) => {
          const i3 = C.join(e3, `.is-fs-case-sensitive-test-${process.pid}`);
          try {
            return t3.writeFileSync(i3, ""), !t3.existsSync(Ee(i3));
          } finally {
            try {
              t3.unlinkSync(i3);
            } catch {
            }
          }
        }, "checkDirectoryCaseWithWrite"), we = _e((e3, t3, i3) => {
          try {
            return ke(e3, i3);
          } catch (e4) {
            if (void 0 === t3) return ke(w.tmpdir(), i3);
            throw e4;
          }
        }, "checkDirectoryCaseWithFallback"), Ce = _e((e3, t3 = E, i3 = true) => {
          const n2 = null != e3 ? e3 : process.cwd();
          if (i3 && be.has(n2)) return be.get(n2);
          let a2;
          const c2 = Ee(n2);
          return a2 = c2 !== n2 && t3.existsSync(n2) ? !t3.existsSync(c2) : we(n2, e3, t3), i3 && be.set(n2, a2), a2;
        }, "isFsCaseSensitive"), { join: Se } = a.posix, Ie = { ts: [".ts", ".tsx", ".d.ts"], cts: [".cts", ".d.cts"], mts: [".mts", ".d.mts"] }, Te = r((e3) => {
          const t3 = [...Ie.ts], i3 = [...Ie.cts], n2 = [...Ie.mts];
          return null != e3 && e3.allowJs && (t3.push(".js", ".jsx"), i3.push(".cjs"), n2.push(".mjs")), [...t3, ...i3, ...n2];
        }, "getSupportedExtensions"), Re = r((e3) => {
          const t3 = [];
          if (!e3) return t3;
          const { outDir: i3, declarationDir: n2 } = e3;
          return i3 && t3.push(i3), n2 && t3.push(n2), t3;
        }, "getDefaultExcludeSpec"), Ae = r((e3) => e3.replaceAll(/[.*+?^${}()|[\]\\]/g, String.raw`\$&`), "escapeForRegexp"), Le = `(?!(${["node_modules", "bower_components", "jspm_packages"].join("|")})(/|$))`, Oe = /(?:^|\/)[^.*?]+$/, De = "**/*", Ve = "[^/]", Ue = "[^./]", Me = "win32" === process.platform, je = r(({ config: e3, path: t3 }, i3 = Ce()) => {
          if ("extends" in e3) throw new Error("tsconfig#extends must be resolved. Use getTsconfig or parseTsconfig to resolve it.");
          if (!a.isAbsolute(t3)) throw new Error("The tsconfig path must be absolute");
          Me && (t3 = h(t3));
          const n2 = a.dirname(t3), { files: c2, include: l2, exclude: y2, compilerOptions: E2 } = e3, w2 = r((e4) => a.isAbsolute(e4) ? e4 : Se(n2, e4), "resolvePattern"), C2 = null == c2 ? void 0 : c2.map(w2), S2 = Te(E2), I2 = i3 ? "" : "i", N2 = (y2 || Re(E2)).map((e4) => {
            const t4 = w2(e4), i4 = Ae(t4).replaceAll(String.raw`\*\*/`, "(.+/)?").replaceAll(String.raw`\*`, `${Ve}*`).replaceAll(String.raw`\?`, Ve);
            return new RegExp(`^${i4}($|/)`, I2);
          }), O2 = c2 || l2 ? l2 : [De], j2 = O2 ? O2.map((e4) => {
            let t4 = w2(e4);
            Oe.test(t4) && (t4 = Se(t4, De));
            const i4 = Ae(t4).replaceAll(String.raw`/\*\*`, `(/${Le}${Ue}${Ve}*)*?`).replaceAll(/(\/)?\\\*/g, (e5, t5) => {
              const i5 = `(${Ue}|(\\.(?!min\\.js$))?)*`;
              return t5 ? `/${Le}${Ue}${i5}` : i5;
            }).replaceAll(/(\/)?\\\?/g, (e5, t5) => t5 ? `/${Le}${Ve}` : Ve);
            return new RegExp(`^${i4}$`, I2);
          }) : void 0;
          return (t4) => {
            if (!a.isAbsolute(t4)) throw new Error("filePath must be absolute");
            return Me && (t4 = h(t4)), null != C2 && C2.includes(t4) || S2.some((e4) => t4.endsWith(e4)) && !N2.some((e4) => e4.test(t4)) && j2 && j2.some((e4) => e4.test(t4)) ? e3 : void 0;
          };
        }, "createFilesMatcher"), Fe = r((e3, t3, i3) => {
          const n2 = a.resolve(e3);
          let c2 = h(e3);
          for (; ; ) {
            const e4 = j(c2, t3, i3);
            if (!e4) return;
            const l2 = a.resolve(e4), y2 = ve(l2, i3), E2 = { path: h(l2), config: y2 };
            if (je(E2)(n2)) return E2;
            const w2 = a.dirname(e4), C2 = a.dirname(w2);
            if (C2 === w2) return;
            c2 = C2;
          }
        }, "findConfigApplicable"), Be = r((e3 = process.cwd(), t3 = "tsconfig.json", i3 = /* @__PURE__ */ new Map(), n2 = false) => {
          var a2;
          return n2 ? null == (a2 = Fe(e3, t3, i3)) ? void 0 : a2.path : j(h(e3), t3, i3);
        }, "findTsconfig"), $e = r((e3 = process.cwd(), t3 = "tsconfig.json", i3 = /* @__PURE__ */ new Map(), n2 = false) => {
          var a2;
          if (!n2) {
            const n3 = Be(e3, t3, i3);
            if (!n3) return null;
            return { path: n3, config: ve(n3, i3) };
          }
          return null != (a2 = Fe(e3, t3, i3)) ? a2 : null;
        }, "getTsconfig"), qe = /\*/g, Ge = r((e3, t3) => {
          const i3 = e3.match(qe);
          if (i3 && i3.length > 1) throw new Error(t3);
        }, "assertStarCount"), Ke = r((e3) => {
          if (e3.includes("*")) {
            const [t3, i3] = e3.split("*");
            return { prefix: t3, suffix: i3 };
          }
          return e3;
        }, "parsePattern"), He = r(({ prefix: e3, suffix: t3 }, i3) => i3.startsWith(e3) && i3.endsWith(t3), "isPatternMatch"), ze = r((e3, t3, i3) => Object.entries(e3).map(([e4, n2]) => (Ge(e4, `Pattern '${e4}' can have at most one '*' character.`), { pattern: Ke(e4), substitutions: n2.map((n3) => {
          if (Ge(n3, `Substitution '${n3}' in pattern '${e4}' can have at most one '*' character.`), !t3 && !F.test(n3) && !a.isAbsolute(n3)) throw new Error("Non-relative paths are not allowed when 'baseUrl' is not set. Did you forget a leading './'?");
          return a.resolve(i3, n3);
        }) })), "parsePaths"), Je = r((e3) => {
          const { compilerOptions: t3 } = e3.config;
          if (!t3) return null;
          const { baseUrl: i3, paths: n2 } = t3;
          if (!i3 && !n2) return null;
          const c2 = te in t3 && t3[te], l2 = a.resolve(a.dirname(e3.path), i3 || c2 || "."), y2 = n2 ? ze(n2, i3, l2) : [];
          return (e4) => {
            if (F.test(e4)) return [];
            const t4 = [];
            for (const i4 of y2) {
              if (i4.pattern === e4) return i4.substitutions.map(h);
              "string" != typeof i4.pattern && t4.push(i4);
            }
            let n3, c3 = -1;
            for (const i4 of t4) He(i4.pattern, e4) && i4.pattern.prefix.length > c3 && (c3 = i4.pattern.prefix.length, n3 = i4);
            if (!n3) return i3 ? [h(a.join(l2, e4))] : [];
            const E2 = e4.slice(n3.pattern.prefix.length, e4.length - n3.pattern.suffix.length);
            return n3.substitutions.map((e5) => h(e5.replace("*", E2)));
          };
        }, "createPathsMatcher");
        t2.createPathsMatcher = Je, t2.getTsconfig = $e;
      }, "./node_modules/.pnpm/resolve-pkg-maps@1.0.0/node_modules/resolve-pkg-maps/dist/index.cjs"(e2, t2) {
        "use strict";
        Object.defineProperty(t2, "__esModule", { value: true });
        const d = (e3) => null !== e3 && "object" == typeof e3, s = (e3, t3) => Object.assign(new Error(`[${e3}]: ${t3}`), { code: e3 }), i2 = "ERR_INVALID_PACKAGE_CONFIG", n = "ERR_INVALID_PACKAGE_TARGET", a = /^\d+$/, c = /^(\.{1,2}|node_modules)$/i, l = /\/|\\/;
        var y, E = ((y = E || {}).Export = "exports", y.Import = "imports", y);
        const f = (e3, t3, y2, E2, w2) => {
          if (null == t3) return [];
          if ("string" == typeof t3) {
            const [i3, ...a2] = t3.split(l);
            if (".." === i3 || a2.some((e4) => c.test(e4))) throw s(n, `Invalid "${e3}" target "${t3}" defined in the package config`);
            return [w2 ? t3.replace(/\*/g, w2) : t3];
          }
          if (Array.isArray(t3)) return t3.flatMap((t4) => f(e3, t4, y2, E2, w2));
          if (d(t3)) {
            for (const n2 of Object.keys(t3)) {
              if (a.test(n2)) throw s(i2, "Cannot contain numeric property keys");
              if ("default" === n2 || E2.includes(n2)) return f(e3, t3[n2], y2, E2, w2);
            }
            return [];
          }
          throw s(n, `Invalid "${e3}" target "${t3}"`);
        }, w = "*", v = (e3, t3) => {
          const i3 = e3.indexOf(w), n2 = t3.indexOf(w);
          return i3 === n2 ? t3.length > e3.length : n2 > i3;
        };
        function A(e3, t3) {
          if (!t3.includes(w) && e3.hasOwnProperty(t3)) return [t3];
          let i3, n2;
          for (const a2 of Object.keys(e3)) if (a2.includes(w)) {
            const [e4, c2, l2] = a2.split(w);
            if (void 0 === l2 && t3.startsWith(e4) && t3.endsWith(c2)) {
              const l3 = t3.slice(e4.length, -c2.length || void 0);
              l3 && (!i3 || v(i3, a2)) && (i3 = a2, n2 = l3);
            }
          }
          return [i3, n2];
        }
        const C = /^\w+:/;
        t2.resolveExports = (e3, t3, a2) => {
          if (!e3) throw new Error('"exports" is required');
          t3 = "" === t3 ? "." : `./${t3}`, ("string" == typeof e3 || Array.isArray(e3) || d(e3) && ((e4) => Object.keys(e4).reduce((e5, t4) => {
            const n2 = "" === t4 || "." !== t4[0];
            if (void 0 === e5 || e5 === n2) return n2;
            throw s(i2, '"exports" cannot contain some keys starting with "." and some not');
          }, void 0))(e3)) && (e3 = { ".": e3 });
          const [c2, l2] = A(e3, t3), y2 = f(E.Export, e3[c2], t3, a2, l2);
          if (0 === y2.length) throw s("ERR_PACKAGE_PATH_NOT_EXPORTED", "." === t3 ? 'No "exports" main defined' : `Package subpath '${t3}' is not defined by "exports"`);
          for (const e4 of y2) if (!e4.startsWith("./") && !C.test(e4)) throw s(n, `Invalid "exports" target "${e4}" defined in the package config`);
          return y2;
        }, t2.resolveImports = (e3, t3, i3) => {
          if (!e3) throw new Error('"imports" is required');
          const [n2, a2] = A(e3, t3), c2 = f(E.Import, e3[n2], t3, i3, a2);
          if (0 === c2.length) throw s("ERR_PACKAGE_IMPORT_NOT_DEFINED", `Package import specifier "${t3}" is not defined in package`);
          return c2;
        };
      } }, t = {};
      function __webpack_require__(i2) {
        var n = t[i2];
        if (void 0 !== n) return n.exports;
        var a = t[i2] = { exports: {} };
        return e[i2](a, a.exports, __webpack_require__), a.exports;
      }
      __webpack_require__.n = (e2) => {
        var t2 = e2 && e2.__esModule ? () => e2.default : () => e2;
        return __webpack_require__.d(t2, { a: t2 }), t2;
      }, __webpack_require__.d = (e2, t2) => {
        for (var i2 in t2) __webpack_require__.o(t2, i2) && !__webpack_require__.o(e2, i2) && Object.defineProperty(e2, i2, { enumerable: true, get: t2[i2] });
      }, __webpack_require__.o = (e2, t2) => Object.prototype.hasOwnProperty.call(e2, t2);
      var i = {};
      (() => {
        "use strict";
        __webpack_require__.d(i, { default: () => createJiti2 });
        const e2 = require("os");
        var t2 = [509, 0, 227, 0, 150, 4, 294, 9, 1368, 2, 2, 1, 6, 3, 41, 2, 5, 0, 166, 1, 574, 3, 9, 9, 7, 9, 32, 4, 318, 1, 78, 5, 71, 10, 50, 3, 123, 2, 54, 14, 32, 10, 3, 1, 11, 3, 46, 10, 8, 0, 46, 9, 7, 2, 37, 13, 2, 9, 6, 1, 45, 0, 13, 2, 49, 13, 9, 3, 2, 11, 83, 11, 7, 0, 3, 0, 158, 11, 6, 9, 7, 3, 56, 1, 2, 6, 3, 1, 3, 2, 10, 0, 11, 1, 3, 6, 4, 4, 68, 8, 2, 0, 3, 0, 2, 3, 2, 4, 2, 0, 15, 1, 83, 17, 10, 9, 5, 0, 82, 19, 13, 9, 214, 6, 3, 8, 28, 1, 83, 16, 16, 9, 82, 12, 9, 9, 7, 19, 58, 14, 5, 9, 243, 14, 166, 9, 71, 5, 2, 1, 3, 3, 2, 0, 2, 1, 13, 9, 120, 6, 3, 6, 4, 0, 29, 9, 41, 6, 2, 3, 9, 0, 10, 10, 47, 15, 199, 7, 137, 9, 54, 7, 2, 7, 17, 9, 57, 21, 2, 13, 123, 5, 4, 0, 2, 1, 2, 6, 2, 0, 9, 9, 49, 4, 2, 1, 2, 4, 9, 9, 55, 9, 266, 3, 10, 1, 2, 0, 49, 6, 4, 4, 14, 10, 5350, 0, 7, 14, 11465, 27, 2343, 9, 87, 9, 39, 4, 60, 6, 26, 9, 535, 9, 470, 0, 2, 54, 8, 3, 82, 0, 12, 1, 19628, 1, 4178, 9, 519, 45, 3, 22, 543, 4, 4, 5, 9, 7, 3, 6, 31, 3, 149, 2, 1418, 49, 513, 54, 5, 49, 9, 0, 15, 0, 23, 4, 2, 14, 1361, 6, 2, 16, 3, 6, 2, 1, 2, 4, 101, 0, 161, 6, 10, 9, 357, 0, 62, 13, 499, 13, 245, 1, 2, 9, 233, 0, 3, 0, 8, 1, 6, 0, 475, 6, 110, 6, 6, 9, 4759, 9, 787719, 239], n = [0, 11, 2, 25, 2, 18, 2, 1, 2, 14, 3, 13, 35, 122, 70, 52, 268, 28, 4, 48, 48, 31, 14, 29, 6, 37, 11, 29, 3, 35, 5, 7, 2, 4, 43, 157, 19, 35, 5, 35, 5, 39, 9, 51, 13, 10, 2, 14, 2, 6, 2, 1, 2, 10, 2, 14, 2, 6, 2, 1, 4, 51, 13, 310, 10, 21, 11, 7, 25, 5, 2, 41, 2, 8, 70, 5, 3, 0, 2, 43, 2, 1, 4, 0, 3, 22, 11, 22, 10, 30, 66, 18, 2, 1, 11, 21, 11, 25, 7, 25, 39, 55, 7, 1, 65, 0, 16, 3, 2, 2, 2, 28, 43, 28, 4, 28, 36, 7, 2, 27, 28, 53, 11, 21, 11, 18, 14, 17, 111, 72, 56, 50, 14, 50, 14, 35, 39, 27, 10, 22, 251, 41, 7, 1, 17, 5, 57, 28, 11, 0, 9, 21, 43, 17, 47, 20, 28, 22, 13, 52, 58, 1, 3, 0, 14, 44, 33, 24, 27, 35, 30, 0, 3, 0, 9, 34, 4, 0, 13, 47, 15, 3, 22, 0, 2, 0, 36, 17, 2, 24, 20, 1, 64, 6, 2, 0, 2, 3, 2, 14, 2, 9, 8, 46, 39, 7, 3, 1, 3, 21, 2, 6, 2, 1, 2, 4, 4, 0, 19, 0, 13, 4, 31, 9, 2, 0, 3, 0, 2, 37, 2, 0, 26, 0, 2, 0, 45, 52, 19, 3, 21, 2, 31, 47, 21, 1, 2, 0, 185, 46, 42, 3, 37, 47, 21, 0, 60, 42, 14, 0, 72, 26, 38, 6, 186, 43, 117, 63, 32, 7, 3, 0, 3, 7, 2, 1, 2, 23, 16, 0, 2, 0, 95, 7, 3, 38, 17, 0, 2, 0, 29, 0, 11, 39, 8, 0, 22, 0, 12, 45, 20, 0, 19, 72, 200, 32, 32, 8, 2, 36, 18, 0, 50, 29, 113, 6, 2, 1, 2, 37, 22, 0, 26, 5, 2, 1, 2, 31, 15, 0, 24, 43, 261, 18, 16, 0, 2, 12, 2, 33, 125, 0, 80, 921, 103, 110, 18, 195, 2637, 96, 16, 1071, 18, 5, 26, 3994, 6, 582, 6842, 29, 1763, 568, 8, 30, 18, 78, 18, 29, 19, 47, 17, 3, 32, 20, 6, 18, 433, 44, 212, 63, 33, 24, 3, 24, 45, 74, 6, 0, 67, 12, 65, 1, 2, 0, 15, 4, 10, 7381, 42, 31, 98, 114, 8702, 3, 2, 6, 2, 1, 2, 290, 16, 0, 30, 2, 3, 0, 15, 3, 9, 395, 2309, 106, 6, 12, 4, 8, 8, 9, 5991, 84, 2, 70, 2, 1, 3, 0, 3, 1, 3, 3, 2, 11, 2, 0, 2, 6, 2, 64, 2, 3, 3, 7, 2, 6, 2, 27, 2, 3, 2, 4, 2, 0, 4, 6, 2, 339, 3, 24, 2, 24, 2, 30, 2, 24, 2, 30, 2, 24, 2, 30, 2, 24, 2, 30, 2, 24, 2, 7, 1845, 30, 7, 5, 262, 61, 147, 44, 11, 6, 17, 0, 322, 29, 19, 43, 485, 27, 229, 29, 3, 0, 208, 30, 2, 2, 2, 1, 2, 6, 3, 4, 10, 1, 225, 6, 2, 3, 2, 1, 2, 14, 2, 196, 60, 67, 8, 0, 1205, 3, 2, 26, 2, 1, 2, 0, 3, 0, 2, 9, 2, 3, 2, 0, 2, 0, 7, 0, 5, 0, 2, 0, 2, 0, 2, 2, 2, 1, 2, 0, 3, 0, 2, 0, 2, 0, 2, 0, 2, 0, 2, 1, 2, 0, 3, 3, 2, 6, 2, 3, 2, 3, 2, 0, 2, 9, 2, 16, 6, 2, 2, 4, 2, 16, 4421, 42719, 33, 4381, 3, 5773, 3, 7472, 16, 621, 2467, 541, 1507, 4938, 6, 8489], a = "\xAA\xB5\xBA\xC0-\xD6\xD8-\xF6\xF8-\u02C1\u02C6-\u02D1\u02E0-\u02E4\u02EC\u02EE\u0370-\u0374\u0376\u0377\u037A-\u037D\u037F\u0386\u0388-\u038A\u038C\u038E-\u03A1\u03A3-\u03F5\u03F7-\u0481\u048A-\u052F\u0531-\u0556\u0559\u0560-\u0588\u05D0-\u05EA\u05EF-\u05F2\u0620-\u064A\u066E\u066F\u0671-\u06D3\u06D5\u06E5\u06E6\u06EE\u06EF\u06FA-\u06FC\u06FF\u0710\u0712-\u072F\u074D-\u07A5\u07B1\u07CA-\u07EA\u07F4\u07F5\u07FA\u0800-\u0815\u081A\u0824\u0828\u0840-\u0858\u0860-\u086A\u0870-\u0887\u0889-\u088F\u08A0-\u08C9\u0904-\u0939\u093D\u0950\u0958-\u0961\u0971-\u0980\u0985-\u098C\u098F\u0990\u0993-\u09A8\u09AA-\u09B0\u09B2\u09B6-\u09B9\u09BD\u09CE\u09DC\u09DD\u09DF-\u09E1\u09F0\u09F1\u09FC\u0A05-\u0A0A\u0A0F\u0A10\u0A13-\u0A28\u0A2A-\u0A30\u0A32\u0A33\u0A35\u0A36\u0A38\u0A39\u0A59-\u0A5C\u0A5E\u0A72-\u0A74\u0A85-\u0A8D\u0A8F-\u0A91\u0A93-\u0AA8\u0AAA-\u0AB0\u0AB2\u0AB3\u0AB5-\u0AB9\u0ABD\u0AD0\u0AE0\u0AE1\u0AF9\u0B05-\u0B0C\u0B0F\u0B10\u0B13-\u0B28\u0B2A-\u0B30\u0B32\u0B33\u0B35-\u0B39\u0B3D\u0B5C\u0B5D\u0B5F-\u0B61\u0B71\u0B83\u0B85-\u0B8A\u0B8E-\u0B90\u0B92-\u0B95\u0B99\u0B9A\u0B9C\u0B9E\u0B9F\u0BA3\u0BA4\u0BA8-\u0BAA\u0BAE-\u0BB9\u0BD0\u0C05-\u0C0C\u0C0E-\u0C10\u0C12-\u0C28\u0C2A-\u0C39\u0C3D\u0C58-\u0C5A\u0C5C\u0C5D\u0C60\u0C61\u0C80\u0C85-\u0C8C\u0C8E-\u0C90\u0C92-\u0CA8\u0CAA-\u0CB3\u0CB5-\u0CB9\u0CBD\u0CDC-\u0CDE\u0CE0\u0CE1\u0CF1\u0CF2\u0D04-\u0D0C\u0D0E-\u0D10\u0D12-\u0D3A\u0D3D\u0D4E\u0D54-\u0D56\u0D5F-\u0D61\u0D7A-\u0D7F\u0D85-\u0D96\u0D9A-\u0DB1\u0DB3-\u0DBB\u0DBD\u0DC0-\u0DC6\u0E01-\u0E30\u0E32\u0E33\u0E40-\u0E46\u0E81\u0E82\u0E84\u0E86-\u0E8A\u0E8C-\u0EA3\u0EA5\u0EA7-\u0EB0\u0EB2\u0EB3\u0EBD\u0EC0-\u0EC4\u0EC6\u0EDC-\u0EDF\u0F00\u0F40-\u0F47\u0F49-\u0F6C\u0F88-\u0F8C\u1000-\u102A\u103F\u1050-\u1055\u105A-\u105D\u1061\u1065\u1066\u106E-\u1070\u1075-\u1081\u108E\u10A0-\u10C5\u10C7\u10CD\u10D0-\u10FA\u10FC-\u1248\u124A-\u124D\u1250-\u1256\u1258\u125A-\u125D\u1260-\u1288\u128A-\u128D\u1290-\u12B0\u12B2-\u12B5\u12B8-\u12BE\u12C0\u12C2-\u12C5\u12C8-\u12D6\u12D8-\u1310\u1312-\u1315\u1318-\u135A\u1380-\u138F\u13A0-\u13F5\u13F8-\u13FD\u1401-\u166C\u166F-\u167F\u1681-\u169A\u16A0-\u16EA\u16EE-\u16F8\u1700-\u1711\u171F-\u1731\u1740-\u1751\u1760-\u176C\u176E-\u1770\u1780-\u17B3\u17D7\u17DC\u1820-\u1878\u1880-\u18A8\u18AA\u18B0-\u18F5\u1900-\u191E\u1950-\u196D\u1970-\u1974\u1980-\u19AB\u19B0-\u19C9\u1A00-\u1A16\u1A20-\u1A54\u1AA7\u1B05-\u1B33\u1B45-\u1B4C\u1B83-\u1BA0\u1BAE\u1BAF\u1BBA-\u1BE5\u1C00-\u1C23\u1C4D-\u1C4F\u1C5A-\u1C7D\u1C80-\u1C8A\u1C90-\u1CBA\u1CBD-\u1CBF\u1CE9-\u1CEC\u1CEE-\u1CF3\u1CF5\u1CF6\u1CFA\u1D00-\u1DBF\u1E00-\u1F15\u1F18-\u1F1D\u1F20-\u1F45\u1F48-\u1F4D\u1F50-\u1F57\u1F59\u1F5B\u1F5D\u1F5F-\u1F7D\u1F80-\u1FB4\u1FB6-\u1FBC\u1FBE\u1FC2-\u1FC4\u1FC6-\u1FCC\u1FD0-\u1FD3\u1FD6-\u1FDB\u1FE0-\u1FEC\u1FF2-\u1FF4\u1FF6-\u1FFC\u2071\u207F\u2090-\u209C\u2102\u2107\u210A-\u2113\u2115\u2118-\u211D\u2124\u2126\u2128\u212A-\u2139\u213C-\u213F\u2145-\u2149\u214E\u2160-\u2188\u2C00-\u2CE4\u2CEB-\u2CEE\u2CF2\u2CF3\u2D00-\u2D25\u2D27\u2D2D\u2D30-\u2D67\u2D6F\u2D80-\u2D96\u2DA0-\u2DA6\u2DA8-\u2DAE\u2DB0-\u2DB6\u2DB8-\u2DBE\u2DC0-\u2DC6\u2DC8-\u2DCE\u2DD0-\u2DD6\u2DD8-\u2DDE\u3005-\u3007\u3021-\u3029\u3031-\u3035\u3038-\u303C\u3041-\u3096\u309B-\u309F\u30A1-\u30FA\u30FC-\u30FF\u3105-\u312F\u3131-\u318E\u31A0-\u31BF\u31F0-\u31FF\u3400-\u4DBF\u4E00-\uA48C\uA4D0-\uA4FD\uA500-\uA60C\uA610-\uA61F\uA62A\uA62B\uA640-\uA66E\uA67F-\uA69D\uA6A0-\uA6EF\uA717-\uA71F\uA722-\uA788\uA78B-\uA7DC\uA7F1-\uA801\uA803-\uA805\uA807-\uA80A\uA80C-\uA822\uA840-\uA873\uA882-\uA8B3\uA8F2-\uA8F7\uA8FB\uA8FD\uA8FE\uA90A-\uA925\uA930-\uA946\uA960-\uA97C\uA984-\uA9B2\uA9CF\uA9E0-\uA9E4\uA9E6-\uA9EF\uA9FA-\uA9FE\uAA00-\uAA28\uAA40-\uAA42\uAA44-\uAA4B\uAA60-\uAA76\uAA7A\uAA7E-\uAAAF\uAAB1\uAAB5\uAAB6\uAAB9-\uAABD\uAAC0\uAAC2\uAADB-\uAADD\uAAE0-\uAAEA\uAAF2-\uAAF4\uAB01-\uAB06\uAB09-\uAB0E\uAB11-\uAB16\uAB20-\uAB26\uAB28-\uAB2E\uAB30-\uAB5A\uAB5C-\uAB69\uAB70-\uABE2\uAC00-\uD7A3\uD7B0-\uD7C6\uD7CB-\uD7FB\uF900-\uFA6D\uFA70-\uFAD9\uFB00-\uFB06\uFB13-\uFB17\uFB1D\uFB1F-\uFB28\uFB2A-\uFB36\uFB38-\uFB3C\uFB3E\uFB40\uFB41\uFB43\uFB44\uFB46-\uFBB1\uFBD3-\uFD3D\uFD50-\uFD8F\uFD92-\uFDC7\uFDF0-\uFDFB\uFE70-\uFE74\uFE76-\uFEFC\uFF21-\uFF3A\uFF41-\uFF5A\uFF66-\uFFBE\uFFC2-\uFFC7\uFFCA-\uFFCF\uFFD2-\uFFD7\uFFDA-\uFFDC", c = { 3: "abstract boolean byte char class double enum export extends final float goto implements import int interface long native package private protected public short static super synchronized throws transient volatile", 5: "class enum extends super const export import", 6: "enum", strict: "implements interface let package private protected public static yield", strictBind: "eval arguments" }, l = "break case catch continue debugger default do else finally for function if return switch throw try var while with null true false instanceof typeof void delete new in this", y = { 5: l, "5module": l + " export import", 6: l + " const class extends export import super" }, E = /^in(stanceof)?$/, w = new RegExp("[" + a + "]"), C = new RegExp("[" + a + "\u200C\u200D\xB7\u0300-\u036F\u0387\u0483-\u0487\u0591-\u05BD\u05BF\u05C1\u05C2\u05C4\u05C5\u05C7\u0610-\u061A\u064B-\u0669\u0670\u06D6-\u06DC\u06DF-\u06E4\u06E7\u06E8\u06EA-\u06ED\u06F0-\u06F9\u0711\u0730-\u074A\u07A6-\u07B0\u07C0-\u07C9\u07EB-\u07F3\u07FD\u0816-\u0819\u081B-\u0823\u0825-\u0827\u0829-\u082D\u0859-\u085B\u0897-\u089F\u08CA-\u08E1\u08E3-\u0903\u093A-\u093C\u093E-\u094F\u0951-\u0957\u0962\u0963\u0966-\u096F\u0981-\u0983\u09BC\u09BE-\u09C4\u09C7\u09C8\u09CB-\u09CD\u09D7\u09E2\u09E3\u09E6-\u09EF\u09FE\u0A01-\u0A03\u0A3C\u0A3E-\u0A42\u0A47\u0A48\u0A4B-\u0A4D\u0A51\u0A66-\u0A71\u0A75\u0A81-\u0A83\u0ABC\u0ABE-\u0AC5\u0AC7-\u0AC9\u0ACB-\u0ACD\u0AE2\u0AE3\u0AE6-\u0AEF\u0AFA-\u0AFF\u0B01-\u0B03\u0B3C\u0B3E-\u0B44\u0B47\u0B48\u0B4B-\u0B4D\u0B55-\u0B57\u0B62\u0B63\u0B66-\u0B6F\u0B82\u0BBE-\u0BC2\u0BC6-\u0BC8\u0BCA-\u0BCD\u0BD7\u0BE6-\u0BEF\u0C00-\u0C04\u0C3C\u0C3E-\u0C44\u0C46-\u0C48\u0C4A-\u0C4D\u0C55\u0C56\u0C62\u0C63\u0C66-\u0C6F\u0C81-\u0C83\u0CBC\u0CBE-\u0CC4\u0CC6-\u0CC8\u0CCA-\u0CCD\u0CD5\u0CD6\u0CE2\u0CE3\u0CE6-\u0CEF\u0CF3\u0D00-\u0D03\u0D3B\u0D3C\u0D3E-\u0D44\u0D46-\u0D48\u0D4A-\u0D4D\u0D57\u0D62\u0D63\u0D66-\u0D6F\u0D81-\u0D83\u0DCA\u0DCF-\u0DD4\u0DD6\u0DD8-\u0DDF\u0DE6-\u0DEF\u0DF2\u0DF3\u0E31\u0E34-\u0E3A\u0E47-\u0E4E\u0E50-\u0E59\u0EB1\u0EB4-\u0EBC\u0EC8-\u0ECE\u0ED0-\u0ED9\u0F18\u0F19\u0F20-\u0F29\u0F35\u0F37\u0F39\u0F3E\u0F3F\u0F71-\u0F84\u0F86\u0F87\u0F8D-\u0F97\u0F99-\u0FBC\u0FC6\u102B-\u103E\u1040-\u1049\u1056-\u1059\u105E-\u1060\u1062-\u1064\u1067-\u106D\u1071-\u1074\u1082-\u108D\u108F-\u109D\u135D-\u135F\u1369-\u1371\u1712-\u1715\u1732-\u1734\u1752\u1753\u1772\u1773\u17B4-\u17D3\u17DD\u17E0-\u17E9\u180B-\u180D\u180F-\u1819\u18A9\u1920-\u192B\u1930-\u193B\u1946-\u194F\u19D0-\u19DA\u1A17-\u1A1B\u1A55-\u1A5E\u1A60-\u1A7C\u1A7F-\u1A89\u1A90-\u1A99\u1AB0-\u1ABD\u1ABF-\u1ADD\u1AE0-\u1AEB\u1B00-\u1B04\u1B34-\u1B44\u1B50-\u1B59\u1B6B-\u1B73\u1B80-\u1B82\u1BA1-\u1BAD\u1BB0-\u1BB9\u1BE6-\u1BF3\u1C24-\u1C37\u1C40-\u1C49\u1C50-\u1C59\u1CD0-\u1CD2\u1CD4-\u1CE8\u1CED\u1CF4\u1CF7-\u1CF9\u1DC0-\u1DFF\u200C\u200D\u203F\u2040\u2054\u20D0-\u20DC\u20E1\u20E5-\u20F0\u2CEF-\u2CF1\u2D7F\u2DE0-\u2DFF\u302A-\u302F\u3099\u309A\u30FB\uA620-\uA629\uA66F\uA674-\uA67D\uA69E\uA69F\uA6F0\uA6F1\uA802\uA806\uA80B\uA823-\uA827\uA82C\uA880\uA881\uA8B4-\uA8C5\uA8D0-\uA8D9\uA8E0-\uA8F1\uA8FF-\uA909\uA926-\uA92D\uA947-\uA953\uA980-\uA983\uA9B3-\uA9C0\uA9D0-\uA9D9\uA9E5\uA9F0-\uA9F9\uAA29-\uAA36\uAA43\uAA4C\uAA4D\uAA50-\uAA59\uAA7B-\uAA7D\uAAB0\uAAB2-\uAAB4\uAAB7\uAAB8\uAABE\uAABF\uAAC1\uAAEB-\uAAEF\uAAF5\uAAF6\uABE3-\uABEA\uABEC\uABED\uABF0-\uABF9\uFB1E\uFE00-\uFE0F\uFE20-\uFE2F\uFE33\uFE34\uFE4D-\uFE4F\uFF10-\uFF19\uFF3F\uFF65]");
        function isInAstralSet(e3, t3) {
          for (var i2 = 65536, n2 = 0; n2 < t3.length; n2 += 2) {
            if ((i2 += t3[n2]) > e3) return false;
            if ((i2 += t3[n2 + 1]) >= e3) return true;
          }
          return false;
        }
        function isIdentifierStart(e3, t3) {
          return e3 < 65 ? 36 === e3 : e3 < 91 || (e3 < 97 ? 95 === e3 : e3 < 123 || (e3 <= 65535 ? e3 >= 170 && w.test(String.fromCharCode(e3)) : false !== t3 && isInAstralSet(e3, n)));
        }
        function isIdentifierChar(e3, i2) {
          return e3 < 48 ? 36 === e3 : e3 < 58 || !(e3 < 65) && (e3 < 91 || (e3 < 97 ? 95 === e3 : e3 < 123 || (e3 <= 65535 ? e3 >= 170 && C.test(String.fromCharCode(e3)) : false !== i2 && (isInAstralSet(e3, n) || isInAstralSet(e3, t2)))));
        }
        var acorn_TokenType = function(e3, t3) {
          void 0 === t3 && (t3 = {}), this.label = e3, this.keyword = t3.keyword, this.beforeExpr = !!t3.beforeExpr, this.startsExpr = !!t3.startsExpr, this.isLoop = !!t3.isLoop, this.isAssign = !!t3.isAssign, this.prefix = !!t3.prefix, this.postfix = !!t3.postfix, this.binop = t3.binop || null, this.updateContext = null;
        };
        function binop(e3, t3) {
          return new acorn_TokenType(e3, { beforeExpr: true, binop: t3 });
        }
        var S = { beforeExpr: true }, I = { startsExpr: true }, N = {};
        function kw(e3, t3) {
          return void 0 === t3 && (t3 = {}), t3.keyword = e3, N[e3] = new acorn_TokenType(e3, t3);
        }
        var O = { num: new acorn_TokenType("num", I), regexp: new acorn_TokenType("regexp", I), string: new acorn_TokenType("string", I), name: new acorn_TokenType("name", I), privateId: new acorn_TokenType("privateId", I), eof: new acorn_TokenType("eof"), bracketL: new acorn_TokenType("[", { beforeExpr: true, startsExpr: true }), bracketR: new acorn_TokenType("]"), braceL: new acorn_TokenType("{", { beforeExpr: true, startsExpr: true }), braceR: new acorn_TokenType("}"), parenL: new acorn_TokenType("(", { beforeExpr: true, startsExpr: true }), parenR: new acorn_TokenType(")"), comma: new acorn_TokenType(",", S), semi: new acorn_TokenType(";", S), colon: new acorn_TokenType(":", S), dot: new acorn_TokenType("."), question: new acorn_TokenType("?", S), questionDot: new acorn_TokenType("?."), arrow: new acorn_TokenType("=>", S), template: new acorn_TokenType("template"), invalidTemplate: new acorn_TokenType("invalidTemplate"), ellipsis: new acorn_TokenType("...", S), backQuote: new acorn_TokenType("`", I), dollarBraceL: new acorn_TokenType("${", { beforeExpr: true, startsExpr: true }), eq: new acorn_TokenType("=", { beforeExpr: true, isAssign: true }), assign: new acorn_TokenType("_=", { beforeExpr: true, isAssign: true }), incDec: new acorn_TokenType("++/--", { prefix: true, postfix: true, startsExpr: true }), prefix: new acorn_TokenType("!/~", { beforeExpr: true, prefix: true, startsExpr: true }), logicalOR: binop("||", 1), logicalAND: binop("&&", 2), bitwiseOR: binop("|", 3), bitwiseXOR: binop("^", 4), bitwiseAND: binop("&", 5), equality: binop("==/!=/===/!==", 6), relational: binop("</>/<=/>=", 7), bitShift: binop("<</>>/>>>", 8), plusMin: new acorn_TokenType("+/-", { beforeExpr: true, binop: 9, prefix: true, startsExpr: true }), modulo: binop("%", 10), star: binop("*", 10), slash: binop("/", 10), starstar: new acorn_TokenType("**", { beforeExpr: true }), coalesce: binop("??", 1), _break: kw("break"), _case: kw("case", S), _catch: kw("catch"), _continue: kw("continue"), _debugger: kw("debugger"), _default: kw("default", S), _do: kw("do", { isLoop: true, beforeExpr: true }), _else: kw("else", S), _finally: kw("finally"), _for: kw("for", { isLoop: true }), _function: kw("function", I), _if: kw("if"), _return: kw("return", S), _switch: kw("switch"), _throw: kw("throw", S), _try: kw("try"), _var: kw("var"), _const: kw("const"), _while: kw("while", { isLoop: true }), _with: kw("with"), _new: kw("new", { beforeExpr: true, startsExpr: true }), _this: kw("this", I), _super: kw("super", I), _class: kw("class", I), _extends: kw("extends", S), _export: kw("export"), _import: kw("import", I), _null: kw("null", I), _true: kw("true", I), _false: kw("false", I), _in: kw("in", { beforeExpr: true, binop: 7 }), _instanceof: kw("instanceof", { beforeExpr: true, binop: 7 }), _typeof: kw("typeof", { beforeExpr: true, prefix: true, startsExpr: true }), _void: kw("void", { beforeExpr: true, prefix: true, startsExpr: true }), _delete: kw("delete", { beforeExpr: true, prefix: true, startsExpr: true }) }, j = /\r\n?|\n|\u2028|\u2029/, F = new RegExp(j.source, "g");
        function isNewLine(e3) {
          return 10 === e3 || 13 === e3 || 8232 === e3 || 8233 === e3;
        }
        function nextLineBreak(e3, t3, i2) {
          void 0 === i2 && (i2 = e3.length);
          for (var n2 = t3; n2 < i2; n2++) {
            var a2 = e3.charCodeAt(n2);
            if (isNewLine(a2)) return n2 < i2 - 1 && 13 === a2 && 10 === e3.charCodeAt(n2 + 1) ? n2 + 2 : n2 + 1;
          }
          return -1;
        }
        var B = /[\u1680\u2000-\u200a\u202f\u205f\u3000\ufeff]/, $ = /(?:\s|\/\/.*|\/\*[^]*?\*\/)*/g, q = Object.prototype, W = q.hasOwnProperty, K = q.toString, H = Object.hasOwn || function(e3, t3) {
          return W.call(e3, t3);
        }, Y = Array.isArray || function(e3) {
          return "[object Array]" === K.call(e3);
        }, Q = /* @__PURE__ */ Object.create(null);
        function wordsRegexp(e3) {
          return Q[e3] || (Q[e3] = new RegExp("^(?:" + e3.replace(/ /g, "|") + ")$"));
        }
        function codePointToString(e3) {
          return e3 <= 65535 ? String.fromCharCode(e3) : (e3 -= 65536, String.fromCharCode(55296 + (e3 >> 10), 56320 + (1023 & e3)));
        }
        var Z = /(?:[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?:[^\uD800-\uDBFF]|^)[\uDC00-\uDFFF])/, acorn_Position = function(e3, t3) {
          this.line = e3, this.column = t3;
        };
        acorn_Position.prototype.offset = function(e3) {
          return new acorn_Position(this.line, this.column + e3);
        };
        var acorn_SourceLocation = function(e3, t3, i2) {
          this.start = t3, this.end = i2, null !== e3.sourceFile && (this.source = e3.sourceFile);
        };
        function getLineInfo(e3, t3) {
          for (var i2 = 1, n2 = 0; ; ) {
            var a2 = nextLineBreak(e3, n2, t3);
            if (a2 < 0) return new acorn_Position(i2, t3 - n2);
            ++i2, n2 = a2;
          }
        }
        var X = { ecmaVersion: null, sourceType: "script", onInsertedSemicolon: null, onTrailingComma: null, allowReserved: null, allowReturnOutsideFunction: false, allowImportExportEverywhere: false, allowAwaitOutsideFunction: null, allowSuperOutsideMethod: null, allowHashBang: false, checkPrivateFields: true, locations: false, onToken: null, onComment: null, ranges: false, program: null, sourceFile: null, directSourceFile: null, preserveParens: false }, te = false;
        function getOptions(e3) {
          var t3 = {};
          for (var i2 in X) t3[i2] = e3 && H(e3, i2) ? e3[i2] : X[i2];
          if ("latest" === t3.ecmaVersion ? t3.ecmaVersion = 1e8 : null == t3.ecmaVersion ? (!te && "object" == typeof console && console.warn && (te = true, console.warn("Since Acorn 8.0.0, options.ecmaVersion is required.\nDefaulting to 2020, but this will stop working in the future.")), t3.ecmaVersion = 11) : t3.ecmaVersion >= 2015 && (t3.ecmaVersion -= 2009), null == t3.allowReserved && (t3.allowReserved = t3.ecmaVersion < 5), e3 && null != e3.allowHashBang || (t3.allowHashBang = t3.ecmaVersion >= 14), Y(t3.onToken)) {
            var n2 = t3.onToken;
            t3.onToken = function(e4) {
              return n2.push(e4);
            };
          }
          if (Y(t3.onComment) && (t3.onComment = /* @__PURE__ */ (function(e4, t4) {
            return function(i3, n3, a2, c2, l2, y2) {
              var E2 = { type: i3 ? "Block" : "Line", value: n3, start: a2, end: c2 };
              e4.locations && (E2.loc = new acorn_SourceLocation(this, l2, y2)), e4.ranges && (E2.range = [a2, c2]), t4.push(E2);
            };
          })(t3, t3.onComment)), "commonjs" === t3.sourceType && t3.allowAwaitOutsideFunction) throw new Error("Cannot use allowAwaitOutsideFunction with sourceType: commonjs");
          return t3;
        }
        var ie = 256, se = 259;
        function functionFlags(e3, t3) {
          return 2 | (e3 ? 4 : 0) | (t3 ? 8 : 0);
        }
        var acorn_Parser = function(e3, t3, i2) {
          this.options = e3 = getOptions(e3), this.sourceFile = e3.sourceFile, this.keywords = wordsRegexp(y[e3.ecmaVersion >= 6 ? 6 : "module" === e3.sourceType ? "5module" : 5]);
          var n2 = "";
          true !== e3.allowReserved && (n2 = c[e3.ecmaVersion >= 6 ? 6 : 5 === e3.ecmaVersion ? 5 : 3], "module" === e3.sourceType && (n2 += " await")), this.reservedWords = wordsRegexp(n2);
          var a2 = (n2 ? n2 + " " : "") + c.strict;
          this.reservedWordsStrict = wordsRegexp(a2), this.reservedWordsStrictBind = wordsRegexp(a2 + " " + c.strictBind), this.input = String(t3), this.containsEsc = false, i2 ? (this.pos = i2, this.lineStart = this.input.lastIndexOf("\n", i2 - 1) + 1, this.curLine = this.input.slice(0, this.lineStart).split(j).length) : (this.pos = this.lineStart = 0, this.curLine = 1), this.type = O.eof, this.value = null, this.start = this.end = this.pos, this.startLoc = this.endLoc = this.curPosition(), this.lastTokEndLoc = this.lastTokStartLoc = null, this.lastTokStart = this.lastTokEnd = this.pos, this.context = this.initialContext(), this.exprAllowed = true, this.inModule = "module" === e3.sourceType, this.strict = this.inModule || this.strictDirective(this.pos), this.potentialArrowAt = -1, this.potentialArrowInForAwait = false, this.yieldPos = this.awaitPos = this.awaitIdentPos = 0, this.labels = [], this.undefinedExports = /* @__PURE__ */ Object.create(null), 0 === this.pos && e3.allowHashBang && "#!" === this.input.slice(0, 2) && this.skipLineComment(2), this.scopeStack = [], this.enterScope("commonjs" === this.options.sourceType ? 2 : 1), this.regexpState = null, this.privateNameStack = [];
        }, re = { inFunction: { configurable: true }, inGenerator: { configurable: true }, inAsync: { configurable: true }, canAwait: { configurable: true }, allowReturn: { configurable: true }, allowSuper: { configurable: true }, allowDirectSuper: { configurable: true }, treatFunctionsAsVar: { configurable: true }, allowNewDotTarget: { configurable: true }, allowUsing: { configurable: true }, inClassStaticBlock: { configurable: true } };
        acorn_Parser.prototype.parse = function() {
          var e3 = this.options.program || this.startNode();
          return this.nextToken(), this.parseTopLevel(e3);
        }, re.inFunction.get = function() {
          return (2 & this.currentVarScope().flags) > 0;
        }, re.inGenerator.get = function() {
          return (8 & this.currentVarScope().flags) > 0;
        }, re.inAsync.get = function() {
          return (4 & this.currentVarScope().flags) > 0;
        }, re.canAwait.get = function() {
          for (var e3 = this.scopeStack.length - 1; e3 >= 0; e3--) {
            var t3 = this.scopeStack[e3].flags;
            if (768 & t3) return false;
            if (2 & t3) return (4 & t3) > 0;
          }
          return this.inModule && this.options.ecmaVersion >= 13 || this.options.allowAwaitOutsideFunction;
        }, re.allowReturn.get = function() {
          return !!this.inFunction || !!(this.options.allowReturnOutsideFunction && 1 & this.currentVarScope().flags);
        }, re.allowSuper.get = function() {
          return (64 & this.currentThisScope().flags) > 0 || this.options.allowSuperOutsideMethod;
        }, re.allowDirectSuper.get = function() {
          return (128 & this.currentThisScope().flags) > 0;
        }, re.treatFunctionsAsVar.get = function() {
          return this.treatFunctionsAsVarInScope(this.currentScope());
        }, re.allowNewDotTarget.get = function() {
          for (var e3 = this.scopeStack.length - 1; e3 >= 0; e3--) {
            var t3 = this.scopeStack[e3].flags;
            if (768 & t3 || 2 & t3 && !(16 & t3)) return true;
          }
          return false;
        }, re.allowUsing.get = function() {
          var e3 = this.currentScope().flags;
          return !(1024 & e3) && !(!this.inModule && 1 & e3);
        }, re.inClassStaticBlock.get = function() {
          return (this.currentVarScope().flags & ie) > 0;
        }, acorn_Parser.extend = function() {
          for (var e3 = [], t3 = arguments.length; t3--; ) e3[t3] = arguments[t3];
          for (var i2 = this, n2 = 0; n2 < e3.length; n2++) i2 = e3[n2](i2);
          return i2;
        }, acorn_Parser.parse = function(e3, t3) {
          return new this(t3, e3).parse();
        }, acorn_Parser.parseExpressionAt = function(e3, t3, i2) {
          var n2 = new this(i2, e3, t3);
          return n2.nextToken(), n2.parseExpression();
        }, acorn_Parser.tokenizer = function(e3, t3) {
          return new this(t3, e3);
        }, Object.defineProperties(acorn_Parser.prototype, re);
        var ne = acorn_Parser.prototype, ae = /^(?:'((?:\\[^]|[^'\\])*?)'|"((?:\\[^]|[^"\\])*?)")/;
        ne.strictDirective = function(e3) {
          if (this.options.ecmaVersion < 5) return false;
          for (; ; ) {
            $.lastIndex = e3, e3 += $.exec(this.input)[0].length;
            var t3 = ae.exec(this.input.slice(e3));
            if (!t3) return false;
            if ("use strict" === (t3[1] || t3[2])) {
              $.lastIndex = e3 + t3[0].length;
              var i2 = $.exec(this.input), n2 = i2.index + i2[0].length, a2 = this.input.charAt(n2);
              return ";" === a2 || "}" === a2 || j.test(i2[0]) && !(/[(`.[+\-/*%<>=,?^&]/.test(a2) || "!" === a2 && "=" === this.input.charAt(n2 + 1));
            }
            e3 += t3[0].length, $.lastIndex = e3, e3 += $.exec(this.input)[0].length, ";" === this.input[e3] && e3++;
          }
        }, ne.eat = function(e3) {
          return this.type === e3 && (this.next(), true);
        }, ne.isContextual = function(e3) {
          return this.type === O.name && this.value === e3 && !this.containsEsc;
        }, ne.eatContextual = function(e3) {
          return !!this.isContextual(e3) && (this.next(), true);
        }, ne.expectContextual = function(e3) {
          this.eatContextual(e3) || this.unexpected();
        }, ne.canInsertSemicolon = function() {
          return this.type === O.eof || this.type === O.braceR || j.test(this.input.slice(this.lastTokEnd, this.start));
        }, ne.insertSemicolon = function() {
          if (this.canInsertSemicolon()) return this.options.onInsertedSemicolon && this.options.onInsertedSemicolon(this.lastTokEnd, this.lastTokEndLoc), true;
        }, ne.semicolon = function() {
          this.eat(O.semi) || this.insertSemicolon() || this.unexpected();
        }, ne.afterTrailingComma = function(e3, t3) {
          if (this.type === e3) return this.options.onTrailingComma && this.options.onTrailingComma(this.lastTokStart, this.lastTokStartLoc), t3 || this.next(), true;
        }, ne.expect = function(e3) {
          this.eat(e3) || this.unexpected();
        }, ne.unexpected = function(e3) {
          this.raise(null != e3 ? e3 : this.start, "Unexpected token");
        };
        var acorn_DestructuringErrors = function() {
          this.shorthandAssign = this.trailingComma = this.parenthesizedAssign = this.parenthesizedBind = this.doubleProto = -1;
        };
        ne.checkPatternErrors = function(e3, t3) {
          if (e3) {
            e3.trailingComma > -1 && this.raiseRecoverable(e3.trailingComma, "Comma is not permitted after the rest element");
            var i2 = t3 ? e3.parenthesizedAssign : e3.parenthesizedBind;
            i2 > -1 && this.raiseRecoverable(i2, t3 ? "Assigning to rvalue" : "Parenthesized pattern");
          }
        }, ne.checkExpressionErrors = function(e3, t3) {
          if (!e3) return false;
          var i2 = e3.shorthandAssign, n2 = e3.doubleProto;
          if (!t3) return i2 >= 0 || n2 >= 0;
          i2 >= 0 && this.raise(i2, "Shorthand property assignments are valid only in destructuring patterns"), n2 >= 0 && this.raiseRecoverable(n2, "Redefinition of __proto__ property");
        }, ne.checkYieldAwaitInDefaultParams = function() {
          this.yieldPos && (!this.awaitPos || this.yieldPos < this.awaitPos) && this.raise(this.yieldPos, "Yield expression cannot be a default value"), this.awaitPos && this.raise(this.awaitPos, "Await expression cannot be a default value");
        }, ne.isSimpleAssignTarget = function(e3) {
          return "ParenthesizedExpression" === e3.type ? this.isSimpleAssignTarget(e3.expression) : "Identifier" === e3.type || "MemberExpression" === e3.type;
        };
        var oe = acorn_Parser.prototype;
        oe.parseTopLevel = function(e3) {
          var t3 = /* @__PURE__ */ Object.create(null);
          for (e3.body || (e3.body = []); this.type !== O.eof; ) {
            var i2 = this.parseStatement(null, true, t3);
            e3.body.push(i2);
          }
          if (this.inModule) for (var n2 = 0, a2 = Object.keys(this.undefinedExports); n2 < a2.length; n2 += 1) {
            var c2 = a2[n2];
            this.raiseRecoverable(this.undefinedExports[c2].start, "Export '" + c2 + "' is not defined");
          }
          return this.adaptDirectivePrologue(e3.body), this.next(), e3.sourceType = "commonjs" === this.options.sourceType ? "script" : this.options.sourceType, this.finishNode(e3, "Program");
        };
        var ce = { kind: "loop" }, he = { kind: "switch" };
        oe.isLet = function(e3) {
          if (this.options.ecmaVersion < 6 || !this.isContextual("let")) return false;
          $.lastIndex = this.pos;
          var t3 = $.exec(this.input), i2 = this.pos + t3[0].length, n2 = this.fullCharCodeAt(i2);
          if (91 === n2 || 92 === n2) return true;
          if (e3) return false;
          if (123 === n2) return true;
          if (isIdentifierStart(n2)) {
            var a2 = i2;
            do {
              i2 += n2 <= 65535 ? 1 : 2;
            } while (isIdentifierChar(n2 = this.fullCharCodeAt(i2)));
            if (92 === n2) return true;
            var c2 = this.input.slice(a2, i2);
            if (!E.test(c2)) return true;
          }
          return false;
        }, oe.isAsyncFunction = function() {
          if (this.options.ecmaVersion < 8 || !this.isContextual("async")) return false;
          $.lastIndex = this.pos;
          var e3, t3 = $.exec(this.input), i2 = this.pos + t3[0].length;
          return !(j.test(this.input.slice(this.pos, i2)) || "function" !== this.input.slice(i2, i2 + 8) || i2 + 8 !== this.input.length && (isIdentifierChar(e3 = this.fullCharCodeAt(i2 + 8)) || 92 === e3));
        }, oe.isUsingKeyword = function(e3, t3) {
          if (this.options.ecmaVersion < 17 || !this.isContextual(e3 ? "await" : "using")) return false;
          $.lastIndex = this.pos;
          var i2 = $.exec(this.input), n2 = this.pos + i2[0].length;
          if (j.test(this.input.slice(this.pos, n2))) return false;
          if (e3) {
            var a2, c2 = n2 + 5;
            if ("using" !== this.input.slice(n2, c2) || c2 === this.input.length || isIdentifierChar(a2 = this.fullCharCodeAt(c2)) || 92 === a2) return false;
            $.lastIndex = c2;
            var l2 = $.exec(this.input);
            if (n2 = c2 + l2[0].length, l2 && j.test(this.input.slice(c2, n2))) return false;
          }
          var y2 = this.fullCharCodeAt(n2);
          if (!isIdentifierStart(y2) && 92 !== y2) return false;
          var w2 = n2;
          do {
            n2 += y2 <= 65535 ? 1 : 2;
          } while (isIdentifierChar(y2 = this.fullCharCodeAt(n2)));
          if (92 === y2) return true;
          var C2 = this.input.slice(w2, n2);
          return !(E.test(C2) || t3 && "of" === C2);
        }, oe.isAwaitUsing = function(e3) {
          return this.isUsingKeyword(true, e3);
        }, oe.isUsing = function(e3) {
          return this.isUsingKeyword(false, e3);
        }, oe.parseStatement = function(e3, t3, i2) {
          var n2, a2 = this.type, c2 = this.startNode();
          switch (this.isLet(e3) && (a2 = O._var, n2 = "let"), a2) {
            case O._break:
            case O._continue:
              return this.parseBreakContinueStatement(c2, a2.keyword);
            case O._debugger:
              return this.parseDebuggerStatement(c2);
            case O._do:
              return this.parseDoStatement(c2);
            case O._for:
              return this.parseForStatement(c2);
            case O._function:
              return e3 && (this.strict || "if" !== e3 && "label" !== e3) && this.options.ecmaVersion >= 6 && this.unexpected(), this.parseFunctionStatement(c2, false, !e3);
            case O._class:
              return e3 && this.unexpected(), this.parseClass(c2, true);
            case O._if:
              return this.parseIfStatement(c2);
            case O._return:
              return this.parseReturnStatement(c2);
            case O._switch:
              return this.parseSwitchStatement(c2);
            case O._throw:
              return this.parseThrowStatement(c2);
            case O._try:
              return this.parseTryStatement(c2);
            case O._const:
            case O._var:
              return n2 = n2 || this.value, e3 && "var" !== n2 && this.unexpected(), this.parseVarStatement(c2, n2);
            case O._while:
              return this.parseWhileStatement(c2);
            case O._with:
              return this.parseWithStatement(c2);
            case O.braceL:
              return this.parseBlock(true, c2);
            case O.semi:
              return this.parseEmptyStatement(c2);
            case O._export:
            case O._import:
              if (this.options.ecmaVersion > 10 && a2 === O._import) {
                $.lastIndex = this.pos;
                var l2 = $.exec(this.input), y2 = this.pos + l2[0].length, E2 = this.input.charCodeAt(y2);
                if (40 === E2 || 46 === E2) return this.parseExpressionStatement(c2, this.parseExpression());
              }
              return this.options.allowImportExportEverywhere || (t3 || this.raise(this.start, "'import' and 'export' may only appear at the top level"), this.inModule || this.raise(this.start, "'import' and 'export' may appear only with 'sourceType: module'")), a2 === O._import ? this.parseImport(c2) : this.parseExport(c2, i2);
            default:
              if (this.isAsyncFunction()) return e3 && this.unexpected(), this.next(), this.parseFunctionStatement(c2, true, !e3);
              var w2 = this.isAwaitUsing(false) ? "await using" : this.isUsing(false) ? "using" : null;
              if (w2) return this.allowUsing || this.raise(this.start, "Using declaration cannot appear in the top level when source type is `script` or in the bare case statement"), "await using" === w2 && (this.canAwait || this.raise(this.start, "Await using cannot appear outside of async function"), this.next()), this.next(), this.parseVar(c2, false, w2), this.semicolon(), this.finishNode(c2, "VariableDeclaration");
              var C2 = this.value, S2 = this.parseExpression();
              return a2 === O.name && "Identifier" === S2.type && this.eat(O.colon) ? this.parseLabeledStatement(c2, C2, S2, e3) : this.parseExpressionStatement(c2, S2);
          }
        }, oe.parseBreakContinueStatement = function(e3, t3) {
          var i2 = "break" === t3;
          this.next(), this.eat(O.semi) || this.insertSemicolon() ? e3.label = null : this.type !== O.name ? this.unexpected() : (e3.label = this.parseIdent(), this.semicolon());
          for (var n2 = 0; n2 < this.labels.length; ++n2) {
            var a2 = this.labels[n2];
            if (null == e3.label || a2.name === e3.label.name) {
              if (null != a2.kind && (i2 || "loop" === a2.kind)) break;
              if (e3.label && i2) break;
            }
          }
          return n2 === this.labels.length && this.raise(e3.start, "Unsyntactic " + t3), this.finishNode(e3, i2 ? "BreakStatement" : "ContinueStatement");
        }, oe.parseDebuggerStatement = function(e3) {
          return this.next(), this.semicolon(), this.finishNode(e3, "DebuggerStatement");
        }, oe.parseDoStatement = function(e3) {
          return this.next(), this.labels.push(ce), e3.body = this.parseStatement("do"), this.labels.pop(), this.expect(O._while), e3.test = this.parseParenExpression(), this.options.ecmaVersion >= 6 ? this.eat(O.semi) : this.semicolon(), this.finishNode(e3, "DoWhileStatement");
        }, oe.parseForStatement = function(e3) {
          this.next();
          var t3 = this.options.ecmaVersion >= 9 && this.canAwait && this.eatContextual("await") ? this.lastTokStart : -1;
          if (this.labels.push(ce), this.enterScope(0), this.expect(O.parenL), this.type === O.semi) return t3 > -1 && this.unexpected(t3), this.parseFor(e3, null);
          var i2 = this.isLet();
          if (this.type === O._var || this.type === O._const || i2) {
            var n2 = this.startNode(), a2 = i2 ? "let" : this.value;
            return this.next(), this.parseVar(n2, true, a2), this.finishNode(n2, "VariableDeclaration"), this.parseForAfterInit(e3, n2, t3);
          }
          var c2 = this.isContextual("let"), l2 = false, y2 = this.isUsing(true) ? "using" : this.isAwaitUsing(true) ? "await using" : null;
          if (y2) {
            var E2 = this.startNode();
            return this.next(), "await using" === y2 && (this.canAwait || this.raise(this.start, "Await using cannot appear outside of async function"), this.next()), this.parseVar(E2, true, y2), this.finishNode(E2, "VariableDeclaration"), this.parseForAfterInit(e3, E2, t3);
          }
          var w2 = this.containsEsc, C2 = new acorn_DestructuringErrors(), S2 = this.start, I2 = t3 > -1 ? this.parseExprSubscripts(C2, "await") : this.parseExpression(true, C2);
          return this.type === O._in || (l2 = this.options.ecmaVersion >= 6 && this.isContextual("of")) ? (t3 > -1 ? (this.type === O._in && this.unexpected(t3), e3.await = true) : l2 && this.options.ecmaVersion >= 8 && (I2.start !== S2 || w2 || "Identifier" !== I2.type || "async" !== I2.name ? this.options.ecmaVersion >= 9 && (e3.await = false) : this.unexpected()), c2 && l2 && this.raise(I2.start, "The left-hand side of a for-of loop may not start with 'let'."), this.toAssignable(I2, false, C2), this.checkLValPattern(I2), this.parseForIn(e3, I2)) : (this.checkExpressionErrors(C2, true), t3 > -1 && this.unexpected(t3), this.parseFor(e3, I2));
        }, oe.parseForAfterInit = function(e3, t3, i2) {
          return (this.type === O._in || this.options.ecmaVersion >= 6 && this.isContextual("of")) && 1 === t3.declarations.length ? (this.options.ecmaVersion >= 9 && (this.type === O._in ? i2 > -1 && this.unexpected(i2) : e3.await = i2 > -1), this.parseForIn(e3, t3)) : (i2 > -1 && this.unexpected(i2), this.parseFor(e3, t3));
        }, oe.parseFunctionStatement = function(e3, t3, i2) {
          return this.next(), this.parseFunction(e3, pe | (i2 ? 0 : ue), false, t3);
        }, oe.parseIfStatement = function(e3) {
          return this.next(), e3.test = this.parseParenExpression(), e3.consequent = this.parseStatement("if"), e3.alternate = this.eat(O._else) ? this.parseStatement("if") : null, this.finishNode(e3, "IfStatement");
        }, oe.parseReturnStatement = function(e3) {
          return this.allowReturn || this.raise(this.start, "'return' outside of function"), this.next(), this.eat(O.semi) || this.insertSemicolon() ? e3.argument = null : (e3.argument = this.parseExpression(), this.semicolon()), this.finishNode(e3, "ReturnStatement");
        }, oe.parseSwitchStatement = function(e3) {
          var t3;
          this.next(), e3.discriminant = this.parseParenExpression(), e3.cases = [], this.expect(O.braceL), this.labels.push(he), this.enterScope(1024);
          for (var i2 = false; this.type !== O.braceR; ) if (this.type === O._case || this.type === O._default) {
            var n2 = this.type === O._case;
            t3 && this.finishNode(t3, "SwitchCase"), e3.cases.push(t3 = this.startNode()), t3.consequent = [], this.next(), n2 ? t3.test = this.parseExpression() : (i2 && this.raiseRecoverable(this.lastTokStart, "Multiple default clauses"), i2 = true, t3.test = null), this.expect(O.colon);
          } else t3 || this.unexpected(), t3.consequent.push(this.parseStatement(null));
          return this.exitScope(), t3 && this.finishNode(t3, "SwitchCase"), this.next(), this.labels.pop(), this.finishNode(e3, "SwitchStatement");
        }, oe.parseThrowStatement = function(e3) {
          return this.next(), j.test(this.input.slice(this.lastTokEnd, this.start)) && this.raise(this.lastTokEnd, "Illegal newline after throw"), e3.argument = this.parseExpression(), this.semicolon(), this.finishNode(e3, "ThrowStatement");
        };
        var le = [];
        oe.parseCatchClauseParam = function() {
          var e3 = this.parseBindingAtom(), t3 = "Identifier" === e3.type;
          return this.enterScope(t3 ? 32 : 0), this.checkLValPattern(e3, t3 ? 4 : 2), this.expect(O.parenR), e3;
        }, oe.parseTryStatement = function(e3) {
          if (this.next(), e3.block = this.parseBlock(), e3.handler = null, this.type === O._catch) {
            var t3 = this.startNode();
            this.next(), this.eat(O.parenL) ? t3.param = this.parseCatchClauseParam() : (this.options.ecmaVersion < 10 && this.unexpected(), t3.param = null, this.enterScope(0)), t3.body = this.parseBlock(false), this.exitScope(), e3.handler = this.finishNode(t3, "CatchClause");
          }
          return e3.finalizer = this.eat(O._finally) ? this.parseBlock() : null, e3.handler || e3.finalizer || this.raise(e3.start, "Missing catch or finally clause"), this.finishNode(e3, "TryStatement");
        }, oe.parseVarStatement = function(e3, t3, i2) {
          return this.next(), this.parseVar(e3, false, t3, i2), this.semicolon(), this.finishNode(e3, "VariableDeclaration");
        }, oe.parseWhileStatement = function(e3) {
          return this.next(), e3.test = this.parseParenExpression(), this.labels.push(ce), e3.body = this.parseStatement("while"), this.labels.pop(), this.finishNode(e3, "WhileStatement");
        }, oe.parseWithStatement = function(e3) {
          return this.strict && this.raise(this.start, "'with' in strict mode"), this.next(), e3.object = this.parseParenExpression(), e3.body = this.parseStatement("with"), this.finishNode(e3, "WithStatement");
        }, oe.parseEmptyStatement = function(e3) {
          return this.next(), this.finishNode(e3, "EmptyStatement");
        }, oe.parseLabeledStatement = function(e3, t3, i2, n2) {
          for (var a2 = 0, c2 = this.labels; a2 < c2.length; a2 += 1) {
            c2[a2].name === t3 && this.raise(i2.start, "Label '" + t3 + "' is already declared");
          }
          for (var l2 = this.type.isLoop ? "loop" : this.type === O._switch ? "switch" : null, y2 = this.labels.length - 1; y2 >= 0; y2--) {
            var E2 = this.labels[y2];
            if (E2.statementStart !== e3.start) break;
            E2.statementStart = this.start, E2.kind = l2;
          }
          return this.labels.push({ name: t3, kind: l2, statementStart: this.start }), e3.body = this.parseStatement(n2 ? -1 === n2.indexOf("label") ? n2 + "label" : n2 : "label"), this.labels.pop(), e3.label = i2, this.finishNode(e3, "LabeledStatement");
        }, oe.parseExpressionStatement = function(e3, t3) {
          return e3.expression = t3, this.semicolon(), this.finishNode(e3, "ExpressionStatement");
        }, oe.parseBlock = function(e3, t3, i2) {
          for (void 0 === e3 && (e3 = true), void 0 === t3 && (t3 = this.startNode()), t3.body = [], this.expect(O.braceL), e3 && this.enterScope(0); this.type !== O.braceR; ) {
            var n2 = this.parseStatement(null);
            t3.body.push(n2);
          }
          return i2 && (this.strict = false), this.next(), e3 && this.exitScope(), this.finishNode(t3, "BlockStatement");
        }, oe.parseFor = function(e3, t3) {
          return e3.init = t3, this.expect(O.semi), e3.test = this.type === O.semi ? null : this.parseExpression(), this.expect(O.semi), e3.update = this.type === O.parenR ? null : this.parseExpression(), this.expect(O.parenR), e3.body = this.parseStatement("for"), this.exitScope(), this.labels.pop(), this.finishNode(e3, "ForStatement");
        }, oe.parseForIn = function(e3, t3) {
          var i2 = this.type === O._in;
          return this.next(), "VariableDeclaration" === t3.type && null != t3.declarations[0].init && (!i2 || this.options.ecmaVersion < 8 || this.strict || "var" !== t3.kind || "Identifier" !== t3.declarations[0].id.type) && this.raise(t3.start, (i2 ? "for-in" : "for-of") + " loop variable declaration may not have an initializer"), e3.left = t3, e3.right = i2 ? this.parseExpression() : this.parseMaybeAssign(), this.expect(O.parenR), e3.body = this.parseStatement("for"), this.exitScope(), this.labels.pop(), this.finishNode(e3, i2 ? "ForInStatement" : "ForOfStatement");
        }, oe.parseVar = function(e3, t3, i2, n2) {
          for (e3.declarations = [], e3.kind = i2; ; ) {
            var a2 = this.startNode();
            if (this.parseVarId(a2, i2), this.eat(O.eq) ? a2.init = this.parseMaybeAssign(t3) : n2 || "const" !== i2 || this.type === O._in || this.options.ecmaVersion >= 6 && this.isContextual("of") ? n2 || "using" !== i2 && "await using" !== i2 || !(this.options.ecmaVersion >= 17) || this.type === O._in || this.isContextual("of") ? n2 || "Identifier" === a2.id.type || t3 && (this.type === O._in || this.isContextual("of")) ? a2.init = null : this.raise(this.lastTokEnd, "Complex binding patterns require an initialization value") : this.raise(this.lastTokEnd, "Missing initializer in " + i2 + " declaration") : this.unexpected(), e3.declarations.push(this.finishNode(a2, "VariableDeclarator")), !this.eat(O.comma)) break;
          }
          return e3;
        }, oe.parseVarId = function(e3, t3) {
          e3.id = "using" === t3 || "await using" === t3 ? this.parseIdent() : this.parseBindingAtom(), this.checkLValPattern(e3.id, "var" === t3 ? 1 : 2, false);
        };
        var pe = 1, ue = 2;
        function isPrivateNameConflicted(e3, t3) {
          var i2 = t3.key.name, n2 = e3[i2], a2 = "true";
          return "MethodDefinition" !== t3.type || "get" !== t3.kind && "set" !== t3.kind || (a2 = (t3.static ? "s" : "i") + t3.kind), "iget" === n2 && "iset" === a2 || "iset" === n2 && "iget" === a2 || "sget" === n2 && "sset" === a2 || "sset" === n2 && "sget" === a2 ? (e3[i2] = "true", false) : !!n2 || (e3[i2] = a2, false);
        }
        function checkKeyName(e3, t3) {
          var i2 = e3.computed, n2 = e3.key;
          return !i2 && ("Identifier" === n2.type && n2.name === t3 || "Literal" === n2.type && n2.value === t3);
        }
        oe.parseFunction = function(e3, t3, i2, n2, a2) {
          this.initFunction(e3), (this.options.ecmaVersion >= 9 || this.options.ecmaVersion >= 6 && !n2) && (this.type === O.star && t3 & ue && this.unexpected(), e3.generator = this.eat(O.star)), this.options.ecmaVersion >= 8 && (e3.async = !!n2), t3 & pe && (e3.id = 4 & t3 && this.type !== O.name ? null : this.parseIdent(), !e3.id || t3 & ue || this.checkLValSimple(e3.id, this.strict || e3.generator || e3.async ? this.treatFunctionsAsVar ? 1 : 2 : 3));
          var c2 = this.yieldPos, l2 = this.awaitPos, y2 = this.awaitIdentPos;
          return this.yieldPos = 0, this.awaitPos = 0, this.awaitIdentPos = 0, this.enterScope(functionFlags(e3.async, e3.generator)), t3 & pe || (e3.id = this.type === O.name ? this.parseIdent() : null), this.parseFunctionParams(e3), this.parseFunctionBody(e3, i2, false, a2), this.yieldPos = c2, this.awaitPos = l2, this.awaitIdentPos = y2, this.finishNode(e3, t3 & pe ? "FunctionDeclaration" : "FunctionExpression");
        }, oe.parseFunctionParams = function(e3) {
          this.expect(O.parenL), e3.params = this.parseBindingList(O.parenR, false, this.options.ecmaVersion >= 8), this.checkYieldAwaitInDefaultParams();
        }, oe.parseClass = function(e3, t3) {
          this.next();
          var i2 = this.strict;
          this.strict = true, this.parseClassId(e3, t3), this.parseClassSuper(e3);
          var n2 = this.enterClassBody(), a2 = this.startNode(), c2 = false;
          for (a2.body = [], this.expect(O.braceL); this.type !== O.braceR; ) {
            var l2 = this.parseClassElement(null !== e3.superClass);
            l2 && (a2.body.push(l2), "MethodDefinition" === l2.type && "constructor" === l2.kind ? (c2 && this.raiseRecoverable(l2.start, "Duplicate constructor in the same class"), c2 = true) : l2.key && "PrivateIdentifier" === l2.key.type && isPrivateNameConflicted(n2, l2) && this.raiseRecoverable(l2.key.start, "Identifier '#" + l2.key.name + "' has already been declared"));
          }
          return this.strict = i2, this.next(), e3.body = this.finishNode(a2, "ClassBody"), this.exitClassBody(), this.finishNode(e3, t3 ? "ClassDeclaration" : "ClassExpression");
        }, oe.parseClassElement = function(e3) {
          if (this.eat(O.semi)) return null;
          var t3 = this.options.ecmaVersion, i2 = this.startNode(), n2 = "", a2 = false, c2 = false, l2 = "method", y2 = false;
          if (this.eatContextual("static")) {
            if (t3 >= 13 && this.eat(O.braceL)) return this.parseClassStaticBlock(i2), i2;
            this.isClassElementNameStart() || this.type === O.star ? y2 = true : n2 = "static";
          }
          if (i2.static = y2, !n2 && t3 >= 8 && this.eatContextual("async") && (!this.isClassElementNameStart() && this.type !== O.star || this.canInsertSemicolon() ? n2 = "async" : c2 = true), !n2 && (t3 >= 9 || !c2) && this.eat(O.star) && (a2 = true), !n2 && !c2 && !a2) {
            var E2 = this.value;
            (this.eatContextual("get") || this.eatContextual("set")) && (this.isClassElementNameStart() ? l2 = E2 : n2 = E2);
          }
          if (n2 ? (i2.computed = false, i2.key = this.startNodeAt(this.lastTokStart, this.lastTokStartLoc), i2.key.name = n2, this.finishNode(i2.key, "Identifier")) : this.parseClassElementName(i2), t3 < 13 || this.type === O.parenL || "method" !== l2 || a2 || c2) {
            var w2 = !i2.static && checkKeyName(i2, "constructor"), C2 = w2 && e3;
            w2 && "method" !== l2 && this.raise(i2.key.start, "Constructor can't have get/set modifier"), i2.kind = w2 ? "constructor" : l2, this.parseClassMethod(i2, a2, c2, C2);
          } else this.parseClassField(i2);
          return i2;
        }, oe.isClassElementNameStart = function() {
          return this.type === O.name || this.type === O.privateId || this.type === O.num || this.type === O.string || this.type === O.bracketL || this.type.keyword;
        }, oe.parseClassElementName = function(e3) {
          this.type === O.privateId ? ("constructor" === this.value && this.raise(this.start, "Classes can't have an element named '#constructor'"), e3.computed = false, e3.key = this.parsePrivateIdent()) : this.parsePropertyName(e3);
        }, oe.parseClassMethod = function(e3, t3, i2, n2) {
          var a2 = e3.key;
          "constructor" === e3.kind ? (t3 && this.raise(a2.start, "Constructor can't be a generator"), i2 && this.raise(a2.start, "Constructor can't be an async method")) : e3.static && checkKeyName(e3, "prototype") && this.raise(a2.start, "Classes may not have a static property named prototype");
          var c2 = e3.value = this.parseMethod(t3, i2, n2);
          return "get" === e3.kind && 0 !== c2.params.length && this.raiseRecoverable(c2.start, "getter should have no params"), "set" === e3.kind && 1 !== c2.params.length && this.raiseRecoverable(c2.start, "setter should have exactly one param"), "set" === e3.kind && "RestElement" === c2.params[0].type && this.raiseRecoverable(c2.params[0].start, "Setter cannot use rest params"), this.finishNode(e3, "MethodDefinition");
        }, oe.parseClassField = function(e3) {
          return checkKeyName(e3, "constructor") ? this.raise(e3.key.start, "Classes can't have a field named 'constructor'") : e3.static && checkKeyName(e3, "prototype") && this.raise(e3.key.start, "Classes can't have a static field named 'prototype'"), this.eat(O.eq) ? (this.enterScope(576), e3.value = this.parseMaybeAssign(), this.exitScope()) : e3.value = null, this.semicolon(), this.finishNode(e3, "PropertyDefinition");
        }, oe.parseClassStaticBlock = function(e3) {
          e3.body = [];
          var t3 = this.labels;
          for (this.labels = [], this.enterScope(320); this.type !== O.braceR; ) {
            var i2 = this.parseStatement(null);
            e3.body.push(i2);
          }
          return this.next(), this.exitScope(), this.labels = t3, this.finishNode(e3, "StaticBlock");
        }, oe.parseClassId = function(e3, t3) {
          this.type === O.name ? (e3.id = this.parseIdent(), t3 && this.checkLValSimple(e3.id, 2, false)) : (true === t3 && this.unexpected(), e3.id = null);
        }, oe.parseClassSuper = function(e3) {
          e3.superClass = this.eat(O._extends) ? this.parseExprSubscripts(null, false) : null;
        }, oe.enterClassBody = function() {
          var e3 = { declared: /* @__PURE__ */ Object.create(null), used: [] };
          return this.privateNameStack.push(e3), e3.declared;
        }, oe.exitClassBody = function() {
          var e3 = this.privateNameStack.pop(), t3 = e3.declared, i2 = e3.used;
          if (this.options.checkPrivateFields) for (var n2 = this.privateNameStack.length, a2 = 0 === n2 ? null : this.privateNameStack[n2 - 1], c2 = 0; c2 < i2.length; ++c2) {
            var l2 = i2[c2];
            H(t3, l2.name) || (a2 ? a2.used.push(l2) : this.raiseRecoverable(l2.start, "Private field '#" + l2.name + "' must be declared in an enclosing class"));
          }
        }, oe.parseExportAllDeclaration = function(e3, t3) {
          return this.options.ecmaVersion >= 11 && (this.eatContextual("as") ? (e3.exported = this.parseModuleExportName(), this.checkExport(t3, e3.exported, this.lastTokStart)) : e3.exported = null), this.expectContextual("from"), this.type !== O.string && this.unexpected(), e3.source = this.parseExprAtom(), this.options.ecmaVersion >= 16 && (e3.attributes = this.parseWithClause()), this.semicolon(), this.finishNode(e3, "ExportAllDeclaration");
        }, oe.parseExport = function(e3, t3) {
          if (this.next(), this.eat(O.star)) return this.parseExportAllDeclaration(e3, t3);
          if (this.eat(O._default)) return this.checkExport(t3, "default", this.lastTokStart), e3.declaration = this.parseExportDefaultDeclaration(), this.finishNode(e3, "ExportDefaultDeclaration");
          if (this.shouldParseExportStatement()) e3.declaration = this.parseExportDeclaration(e3), "VariableDeclaration" === e3.declaration.type ? this.checkVariableExport(t3, e3.declaration.declarations) : this.checkExport(t3, e3.declaration.id, e3.declaration.id.start), e3.specifiers = [], e3.source = null, this.options.ecmaVersion >= 16 && (e3.attributes = []);
          else {
            if (e3.declaration = null, e3.specifiers = this.parseExportSpecifiers(t3), this.eatContextual("from")) this.type !== O.string && this.unexpected(), e3.source = this.parseExprAtom(), this.options.ecmaVersion >= 16 && (e3.attributes = this.parseWithClause());
            else {
              for (var i2 = 0, n2 = e3.specifiers; i2 < n2.length; i2 += 1) {
                var a2 = n2[i2];
                this.checkUnreserved(a2.local), this.checkLocalExport(a2.local), "Literal" === a2.local.type && this.raise(a2.local.start, "A string literal cannot be used as an exported binding without `from`.");
              }
              e3.source = null, this.options.ecmaVersion >= 16 && (e3.attributes = []);
            }
            this.semicolon();
          }
          return this.finishNode(e3, "ExportNamedDeclaration");
        }, oe.parseExportDeclaration = function(e3) {
          return this.parseStatement(null);
        }, oe.parseExportDefaultDeclaration = function() {
          var e3;
          if (this.type === O._function || (e3 = this.isAsyncFunction())) {
            var t3 = this.startNode();
            return this.next(), e3 && this.next(), this.parseFunction(t3, 4 | pe, false, e3);
          }
          if (this.type === O._class) {
            var i2 = this.startNode();
            return this.parseClass(i2, "nullableID");
          }
          var n2 = this.parseMaybeAssign();
          return this.semicolon(), n2;
        }, oe.checkExport = function(e3, t3, i2) {
          e3 && ("string" != typeof t3 && (t3 = "Identifier" === t3.type ? t3.name : t3.value), H(e3, t3) && this.raiseRecoverable(i2, "Duplicate export '" + t3 + "'"), e3[t3] = true);
        }, oe.checkPatternExport = function(e3, t3) {
          var i2 = t3.type;
          if ("Identifier" === i2) this.checkExport(e3, t3, t3.start);
          else if ("ObjectPattern" === i2) for (var n2 = 0, a2 = t3.properties; n2 < a2.length; n2 += 1) {
            var c2 = a2[n2];
            this.checkPatternExport(e3, c2);
          }
          else if ("ArrayPattern" === i2) for (var l2 = 0, y2 = t3.elements; l2 < y2.length; l2 += 1) {
            var E2 = y2[l2];
            E2 && this.checkPatternExport(e3, E2);
          }
          else "Property" === i2 ? this.checkPatternExport(e3, t3.value) : "AssignmentPattern" === i2 ? this.checkPatternExport(e3, t3.left) : "RestElement" === i2 && this.checkPatternExport(e3, t3.argument);
        }, oe.checkVariableExport = function(e3, t3) {
          if (e3) for (var i2 = 0, n2 = t3; i2 < n2.length; i2 += 1) {
            var a2 = n2[i2];
            this.checkPatternExport(e3, a2.id);
          }
        }, oe.shouldParseExportStatement = function() {
          return "var" === this.type.keyword || "const" === this.type.keyword || "class" === this.type.keyword || "function" === this.type.keyword || this.isLet() || this.isAsyncFunction();
        }, oe.parseExportSpecifier = function(e3) {
          var t3 = this.startNode();
          return t3.local = this.parseModuleExportName(), t3.exported = this.eatContextual("as") ? this.parseModuleExportName() : t3.local, this.checkExport(e3, t3.exported, t3.exported.start), this.finishNode(t3, "ExportSpecifier");
        }, oe.parseExportSpecifiers = function(e3) {
          var t3 = [], i2 = true;
          for (this.expect(O.braceL); !this.eat(O.braceR); ) {
            if (i2) i2 = false;
            else if (this.expect(O.comma), this.afterTrailingComma(O.braceR)) break;
            t3.push(this.parseExportSpecifier(e3));
          }
          return t3;
        }, oe.parseImport = function(e3) {
          return this.next(), this.type === O.string ? (e3.specifiers = le, e3.source = this.parseExprAtom()) : (e3.specifiers = this.parseImportSpecifiers(), this.expectContextual("from"), e3.source = this.type === O.string ? this.parseExprAtom() : this.unexpected()), this.options.ecmaVersion >= 16 && (e3.attributes = this.parseWithClause()), this.semicolon(), this.finishNode(e3, "ImportDeclaration");
        }, oe.parseImportSpecifier = function() {
          var e3 = this.startNode();
          return e3.imported = this.parseModuleExportName(), this.eatContextual("as") ? e3.local = this.parseIdent() : (this.checkUnreserved(e3.imported), e3.local = e3.imported), this.checkLValSimple(e3.local, 2), this.finishNode(e3, "ImportSpecifier");
        }, oe.parseImportDefaultSpecifier = function() {
          var e3 = this.startNode();
          return e3.local = this.parseIdent(), this.checkLValSimple(e3.local, 2), this.finishNode(e3, "ImportDefaultSpecifier");
        }, oe.parseImportNamespaceSpecifier = function() {
          var e3 = this.startNode();
          return this.next(), this.expectContextual("as"), e3.local = this.parseIdent(), this.checkLValSimple(e3.local, 2), this.finishNode(e3, "ImportNamespaceSpecifier");
        }, oe.parseImportSpecifiers = function() {
          var e3 = [], t3 = true;
          if (this.type === O.name && (e3.push(this.parseImportDefaultSpecifier()), !this.eat(O.comma))) return e3;
          if (this.type === O.star) return e3.push(this.parseImportNamespaceSpecifier()), e3;
          for (this.expect(O.braceL); !this.eat(O.braceR); ) {
            if (t3) t3 = false;
            else if (this.expect(O.comma), this.afterTrailingComma(O.braceR)) break;
            e3.push(this.parseImportSpecifier());
          }
          return e3;
        }, oe.parseWithClause = function() {
          var e3 = [];
          if (!this.eat(O._with)) return e3;
          this.expect(O.braceL);
          for (var t3 = {}, i2 = true; !this.eat(O.braceR); ) {
            if (i2) i2 = false;
            else if (this.expect(O.comma), this.afterTrailingComma(O.braceR)) break;
            var n2 = this.parseImportAttribute(), a2 = "Identifier" === n2.key.type ? n2.key.name : n2.key.value;
            H(t3, a2) && this.raiseRecoverable(n2.key.start, "Duplicate attribute key '" + a2 + "'"), t3[a2] = true, e3.push(n2);
          }
          return e3;
        }, oe.parseImportAttribute = function() {
          var e3 = this.startNode();
          return e3.key = this.type === O.string ? this.parseExprAtom() : this.parseIdent("never" !== this.options.allowReserved), this.expect(O.colon), this.type !== O.string && this.unexpected(), e3.value = this.parseExprAtom(), this.finishNode(e3, "ImportAttribute");
        }, oe.parseModuleExportName = function() {
          if (this.options.ecmaVersion >= 13 && this.type === O.string) {
            var e3 = this.parseLiteral(this.value);
            return Z.test(e3.value) && this.raise(e3.start, "An export name cannot include a lone surrogate."), e3;
          }
          return this.parseIdent(true);
        }, oe.adaptDirectivePrologue = function(e3) {
          for (var t3 = 0; t3 < e3.length && this.isDirectiveCandidate(e3[t3]); ++t3) e3[t3].directive = e3[t3].expression.raw.slice(1, -1);
        }, oe.isDirectiveCandidate = function(e3) {
          return this.options.ecmaVersion >= 5 && "ExpressionStatement" === e3.type && "Literal" === e3.expression.type && "string" == typeof e3.expression.value && ('"' === this.input[e3.start] || "'" === this.input[e3.start]);
        };
        var de = acorn_Parser.prototype;
        de.toAssignable = function(e3, t3, i2) {
          if (this.options.ecmaVersion >= 6 && e3) switch (e3.type) {
            case "Identifier":
              this.inAsync && "await" === e3.name && this.raise(e3.start, "Cannot use 'await' as identifier inside an async function");
              break;
            case "ObjectPattern":
            case "ArrayPattern":
            case "AssignmentPattern":
            case "RestElement":
              break;
            case "ObjectExpression":
              e3.type = "ObjectPattern", i2 && this.checkPatternErrors(i2, true);
              for (var n2 = 0, a2 = e3.properties; n2 < a2.length; n2 += 1) {
                var c2 = a2[n2];
                this.toAssignable(c2, t3), "RestElement" !== c2.type || "ArrayPattern" !== c2.argument.type && "ObjectPattern" !== c2.argument.type || this.raise(c2.argument.start, "Unexpected token");
              }
              break;
            case "Property":
              "init" !== e3.kind && this.raise(e3.key.start, "Object pattern can't contain getter or setter"), this.toAssignable(e3.value, t3);
              break;
            case "ArrayExpression":
              e3.type = "ArrayPattern", i2 && this.checkPatternErrors(i2, true), this.toAssignableList(e3.elements, t3);
              break;
            case "SpreadElement":
              e3.type = "RestElement", this.toAssignable(e3.argument, t3), "AssignmentPattern" === e3.argument.type && this.raise(e3.argument.start, "Rest elements cannot have a default value");
              break;
            case "AssignmentExpression":
              "=" !== e3.operator && this.raise(e3.left.end, "Only '=' operator can be used for specifying default value."), e3.type = "AssignmentPattern", delete e3.operator, this.toAssignable(e3.left, t3);
              break;
            case "ParenthesizedExpression":
              this.toAssignable(e3.expression, t3, i2);
              break;
            case "ChainExpression":
              this.raiseRecoverable(e3.start, "Optional chaining cannot appear in left-hand side");
              break;
            case "MemberExpression":
              if (!t3) break;
            default:
              this.raise(e3.start, "Assigning to rvalue");
          }
          else i2 && this.checkPatternErrors(i2, true);
          return e3;
        }, de.toAssignableList = function(e3, t3) {
          for (var i2 = e3.length, n2 = 0; n2 < i2; n2++) {
            var a2 = e3[n2];
            a2 && this.toAssignable(a2, t3);
          }
          if (i2) {
            var c2 = e3[i2 - 1];
            6 === this.options.ecmaVersion && t3 && c2 && "RestElement" === c2.type && "Identifier" !== c2.argument.type && this.unexpected(c2.argument.start);
          }
          return e3;
        }, de.parseSpread = function(e3) {
          var t3 = this.startNode();
          return this.next(), t3.argument = this.parseMaybeAssign(false, e3), this.finishNode(t3, "SpreadElement");
        }, de.parseRestBinding = function() {
          var e3 = this.startNode();
          return this.next(), 6 === this.options.ecmaVersion && this.type !== O.name && this.unexpected(), e3.argument = this.parseBindingAtom(), this.finishNode(e3, "RestElement");
        }, de.parseBindingAtom = function() {
          if (this.options.ecmaVersion >= 6) switch (this.type) {
            case O.bracketL:
              var e3 = this.startNode();
              return this.next(), e3.elements = this.parseBindingList(O.bracketR, true, true), this.finishNode(e3, "ArrayPattern");
            case O.braceL:
              return this.parseObj(true);
          }
          return this.parseIdent();
        }, de.parseBindingList = function(e3, t3, i2, n2) {
          for (var a2 = [], c2 = true; !this.eat(e3); ) if (c2 ? c2 = false : this.expect(O.comma), t3 && this.type === O.comma) a2.push(null);
          else {
            if (i2 && this.afterTrailingComma(e3)) break;
            if (this.type === O.ellipsis) {
              var l2 = this.parseRestBinding();
              this.parseBindingListItem(l2), a2.push(l2), this.type === O.comma && this.raiseRecoverable(this.start, "Comma is not permitted after the rest element"), this.expect(e3);
              break;
            }
            a2.push(this.parseAssignableListItem(n2));
          }
          return a2;
        }, de.parseAssignableListItem = function(e3) {
          var t3 = this.parseMaybeDefault(this.start, this.startLoc);
          return this.parseBindingListItem(t3), t3;
        }, de.parseBindingListItem = function(e3) {
          return e3;
        }, de.parseMaybeDefault = function(e3, t3, i2) {
          if (i2 = i2 || this.parseBindingAtom(), this.options.ecmaVersion < 6 || !this.eat(O.eq)) return i2;
          var n2 = this.startNodeAt(e3, t3);
          return n2.left = i2, n2.right = this.parseMaybeAssign(), this.finishNode(n2, "AssignmentPattern");
        }, de.checkLValSimple = function(e3, t3, i2) {
          void 0 === t3 && (t3 = 0);
          var n2 = 0 !== t3;
          switch (e3.type) {
            case "Identifier":
              this.strict && this.reservedWordsStrictBind.test(e3.name) && this.raiseRecoverable(e3.start, (n2 ? "Binding " : "Assigning to ") + e3.name + " in strict mode"), n2 && (2 === t3 && "let" === e3.name && this.raiseRecoverable(e3.start, "let is disallowed as a lexically bound name"), i2 && (H(i2, e3.name) && this.raiseRecoverable(e3.start, "Argument name clash"), i2[e3.name] = true), 5 !== t3 && this.declareName(e3.name, t3, e3.start));
              break;
            case "ChainExpression":
              this.raiseRecoverable(e3.start, "Optional chaining cannot appear in left-hand side");
              break;
            case "MemberExpression":
              n2 && this.raiseRecoverable(e3.start, "Binding member expression");
              break;
            case "ParenthesizedExpression":
              return n2 && this.raiseRecoverable(e3.start, "Binding parenthesized expression"), this.checkLValSimple(e3.expression, t3, i2);
            default:
              this.raise(e3.start, (n2 ? "Binding" : "Assigning to") + " rvalue");
          }
        }, de.checkLValPattern = function(e3, t3, i2) {
          switch (void 0 === t3 && (t3 = 0), e3.type) {
            case "ObjectPattern":
              for (var n2 = 0, a2 = e3.properties; n2 < a2.length; n2 += 1) {
                var c2 = a2[n2];
                this.checkLValInnerPattern(c2, t3, i2);
              }
              break;
            case "ArrayPattern":
              for (var l2 = 0, y2 = e3.elements; l2 < y2.length; l2 += 1) {
                var E2 = y2[l2];
                E2 && this.checkLValInnerPattern(E2, t3, i2);
              }
              break;
            default:
              this.checkLValSimple(e3, t3, i2);
          }
        }, de.checkLValInnerPattern = function(e3, t3, i2) {
          switch (void 0 === t3 && (t3 = 0), e3.type) {
            case "Property":
              this.checkLValInnerPattern(e3.value, t3, i2);
              break;
            case "AssignmentPattern":
              this.checkLValPattern(e3.left, t3, i2);
              break;
            case "RestElement":
              this.checkLValPattern(e3.argument, t3, i2);
              break;
            default:
              this.checkLValPattern(e3, t3, i2);
          }
        };
        var acorn_TokContext = function(e3, t3, i2, n2, a2) {
          this.token = e3, this.isExpr = !!t3, this.preserveSpace = !!i2, this.override = n2, this.generator = !!a2;
        }, fe = { b_stat: new acorn_TokContext("{", false), b_expr: new acorn_TokContext("{", true), b_tmpl: new acorn_TokContext("${", false), p_stat: new acorn_TokContext("(", false), p_expr: new acorn_TokContext("(", true), q_tmpl: new acorn_TokContext("`", true, true, function(e3) {
          return e3.tryReadTemplateToken();
        }), f_stat: new acorn_TokContext("function", false), f_expr: new acorn_TokContext("function", true), f_expr_gen: new acorn_TokContext("function", true, false, null, true), f_gen: new acorn_TokContext("function", false, false, null, true) }, me = acorn_Parser.prototype;
        me.initialContext = function() {
          return [fe.b_stat];
        }, me.curContext = function() {
          return this.context[this.context.length - 1];
        }, me.braceIsBlock = function(e3) {
          var t3 = this.curContext();
          return t3 === fe.f_expr || t3 === fe.f_stat || (e3 !== O.colon || t3 !== fe.b_stat && t3 !== fe.b_expr ? e3 === O._return || e3 === O.name && this.exprAllowed ? j.test(this.input.slice(this.lastTokEnd, this.start)) : e3 === O._else || e3 === O.semi || e3 === O.eof || e3 === O.parenR || e3 === O.arrow || (e3 === O.braceL ? t3 === fe.b_stat : e3 !== O._var && e3 !== O._const && e3 !== O.name && !this.exprAllowed) : !t3.isExpr);
        }, me.inGeneratorContext = function() {
          for (var e3 = this.context.length - 1; e3 >= 1; e3--) {
            var t3 = this.context[e3];
            if ("function" === t3.token) return t3.generator;
          }
          return false;
        }, me.updateContext = function(e3) {
          var t3, i2 = this.type;
          i2.keyword && e3 === O.dot ? this.exprAllowed = false : (t3 = i2.updateContext) ? t3.call(this, e3) : this.exprAllowed = i2.beforeExpr;
        }, me.overrideContext = function(e3) {
          this.curContext() !== e3 && (this.context[this.context.length - 1] = e3);
        }, O.parenR.updateContext = O.braceR.updateContext = function() {
          if (1 !== this.context.length) {
            var e3 = this.context.pop();
            e3 === fe.b_stat && "function" === this.curContext().token && (e3 = this.context.pop()), this.exprAllowed = !e3.isExpr;
          } else this.exprAllowed = true;
        }, O.braceL.updateContext = function(e3) {
          this.context.push(this.braceIsBlock(e3) ? fe.b_stat : fe.b_expr), this.exprAllowed = true;
        }, O.dollarBraceL.updateContext = function() {
          this.context.push(fe.b_tmpl), this.exprAllowed = true;
        }, O.parenL.updateContext = function(e3) {
          var t3 = e3 === O._if || e3 === O._for || e3 === O._with || e3 === O._while;
          this.context.push(t3 ? fe.p_stat : fe.p_expr), this.exprAllowed = true;
        }, O.incDec.updateContext = function() {
        }, O._function.updateContext = O._class.updateContext = function(e3) {
          !e3.beforeExpr || e3 === O._else || e3 === O.semi && this.curContext() !== fe.p_stat || e3 === O._return && j.test(this.input.slice(this.lastTokEnd, this.start)) || (e3 === O.colon || e3 === O.braceL) && this.curContext() === fe.b_stat ? this.context.push(fe.f_stat) : this.context.push(fe.f_expr), this.exprAllowed = false;
        }, O.colon.updateContext = function() {
          "function" === this.curContext().token && this.context.pop(), this.exprAllowed = true;
        }, O.backQuote.updateContext = function() {
          this.curContext() === fe.q_tmpl ? this.context.pop() : this.context.push(fe.q_tmpl), this.exprAllowed = false;
        }, O.star.updateContext = function(e3) {
          if (e3 === O._function) {
            var t3 = this.context.length - 1;
            this.context[t3] === fe.f_expr ? this.context[t3] = fe.f_expr_gen : this.context[t3] = fe.f_gen;
          }
          this.exprAllowed = true;
        }, O.name.updateContext = function(e3) {
          var t3 = false;
          this.options.ecmaVersion >= 6 && e3 !== O.dot && ("of" === this.value && !this.exprAllowed || "yield" === this.value && this.inGeneratorContext()) && (t3 = true), this.exprAllowed = t3;
        };
        var ge = acorn_Parser.prototype;
        function isLocalVariableAccess(e3) {
          return "Identifier" === e3.type || "ParenthesizedExpression" === e3.type && isLocalVariableAccess(e3.expression);
        }
        function isPrivateFieldAccess(e3) {
          return "MemberExpression" === e3.type && "PrivateIdentifier" === e3.property.type || "ChainExpression" === e3.type && isPrivateFieldAccess(e3.expression) || "ParenthesizedExpression" === e3.type && isPrivateFieldAccess(e3.expression);
        }
        ge.checkPropClash = function(e3, t3, i2) {
          if (!(this.options.ecmaVersion >= 9 && "SpreadElement" === e3.type || this.options.ecmaVersion >= 6 && (e3.computed || e3.method || e3.shorthand))) {
            var n2, a2 = e3.key;
            switch (a2.type) {
              case "Identifier":
                n2 = a2.name;
                break;
              case "Literal":
                n2 = String(a2.value);
                break;
              default:
                return;
            }
            var c2 = e3.kind;
            if (this.options.ecmaVersion >= 6) "__proto__" === n2 && "init" === c2 && (t3.proto && (i2 ? i2.doubleProto < 0 && (i2.doubleProto = a2.start) : this.raiseRecoverable(a2.start, "Redefinition of __proto__ property")), t3.proto = true);
            else {
              var l2 = t3[n2 = "$" + n2];
              if (l2) ("init" === c2 ? this.strict && l2.init || l2.get || l2.set : l2.init || l2[c2]) && this.raiseRecoverable(a2.start, "Redefinition of property");
              else l2 = t3[n2] = { init: false, get: false, set: false };
              l2[c2] = true;
            }
          }
        }, ge.parseExpression = function(e3, t3) {
          var i2 = this.start, n2 = this.startLoc, a2 = this.parseMaybeAssign(e3, t3);
          if (this.type === O.comma) {
            var c2 = this.startNodeAt(i2, n2);
            for (c2.expressions = [a2]; this.eat(O.comma); ) c2.expressions.push(this.parseMaybeAssign(e3, t3));
            return this.finishNode(c2, "SequenceExpression");
          }
          return a2;
        }, ge.parseMaybeAssign = function(e3, t3, i2) {
          if (this.isContextual("yield")) {
            if (this.inGenerator) return this.parseYield(e3);
            this.exprAllowed = false;
          }
          var n2 = false, a2 = -1, c2 = -1, l2 = -1;
          t3 ? (a2 = t3.parenthesizedAssign, c2 = t3.trailingComma, l2 = t3.doubleProto, t3.parenthesizedAssign = t3.trailingComma = -1) : (t3 = new acorn_DestructuringErrors(), n2 = true);
          var y2 = this.start, E2 = this.startLoc;
          this.type !== O.parenL && this.type !== O.name || (this.potentialArrowAt = this.start, this.potentialArrowInForAwait = "await" === e3);
          var w2 = this.parseMaybeConditional(e3, t3);
          if (i2 && (w2 = i2.call(this, w2, y2, E2)), this.type.isAssign) {
            var C2 = this.startNodeAt(y2, E2);
            return C2.operator = this.value, this.type === O.eq && (w2 = this.toAssignable(w2, false, t3)), n2 || (t3.parenthesizedAssign = t3.trailingComma = t3.doubleProto = -1), t3.shorthandAssign >= w2.start && (t3.shorthandAssign = -1), this.type === O.eq ? this.checkLValPattern(w2) : this.checkLValSimple(w2), C2.left = w2, this.next(), C2.right = this.parseMaybeAssign(e3), l2 > -1 && (t3.doubleProto = l2), this.finishNode(C2, "AssignmentExpression");
          }
          return n2 && this.checkExpressionErrors(t3, true), a2 > -1 && (t3.parenthesizedAssign = a2), c2 > -1 && (t3.trailingComma = c2), w2;
        }, ge.parseMaybeConditional = function(e3, t3) {
          var i2 = this.start, n2 = this.startLoc, a2 = this.parseExprOps(e3, t3);
          if (this.checkExpressionErrors(t3)) return a2;
          if (this.eat(O.question)) {
            var c2 = this.startNodeAt(i2, n2);
            return c2.test = a2, c2.consequent = this.parseMaybeAssign(), this.expect(O.colon), c2.alternate = this.parseMaybeAssign(e3), this.finishNode(c2, "ConditionalExpression");
          }
          return a2;
        }, ge.parseExprOps = function(e3, t3) {
          var i2 = this.start, n2 = this.startLoc, a2 = this.parseMaybeUnary(t3, false, false, e3);
          return this.checkExpressionErrors(t3) || a2.start === i2 && "ArrowFunctionExpression" === a2.type ? a2 : this.parseExprOp(a2, i2, n2, -1, e3);
        }, ge.parseExprOp = function(e3, t3, i2, n2, a2) {
          var c2 = this.type.binop;
          if (null != c2 && (!a2 || this.type !== O._in) && c2 > n2) {
            var l2 = this.type === O.logicalOR || this.type === O.logicalAND, y2 = this.type === O.coalesce;
            y2 && (c2 = O.logicalAND.binop);
            var E2 = this.value;
            this.next();
            var w2 = this.start, C2 = this.startLoc, S2 = this.parseExprOp(this.parseMaybeUnary(null, false, false, a2), w2, C2, c2, a2), I2 = this.buildBinary(t3, i2, e3, S2, E2, l2 || y2);
            return (l2 && this.type === O.coalesce || y2 && (this.type === O.logicalOR || this.type === O.logicalAND)) && this.raiseRecoverable(this.start, "Logical expressions and coalesce expressions cannot be mixed. Wrap either by parentheses"), this.parseExprOp(I2, t3, i2, n2, a2);
          }
          return e3;
        }, ge.buildBinary = function(e3, t3, i2, n2, a2, c2) {
          "PrivateIdentifier" === n2.type && this.raise(n2.start, "Private identifier can only be left side of binary expression");
          var l2 = this.startNodeAt(e3, t3);
          return l2.left = i2, l2.operator = a2, l2.right = n2, this.finishNode(l2, c2 ? "LogicalExpression" : "BinaryExpression");
        }, ge.parseMaybeUnary = function(e3, t3, i2, n2) {
          var a2, c2 = this.start, l2 = this.startLoc;
          if (this.isContextual("await") && this.canAwait) a2 = this.parseAwait(n2), t3 = true;
          else if (this.type.prefix) {
            var y2 = this.startNode(), E2 = this.type === O.incDec;
            y2.operator = this.value, y2.prefix = true, this.next(), y2.argument = this.parseMaybeUnary(null, true, E2, n2), this.checkExpressionErrors(e3, true), E2 ? this.checkLValSimple(y2.argument) : this.strict && "delete" === y2.operator && isLocalVariableAccess(y2.argument) ? this.raiseRecoverable(y2.start, "Deleting local variable in strict mode") : "delete" === y2.operator && isPrivateFieldAccess(y2.argument) ? this.raiseRecoverable(y2.start, "Private fields can not be deleted") : t3 = true, a2 = this.finishNode(y2, E2 ? "UpdateExpression" : "UnaryExpression");
          } else if (t3 || this.type !== O.privateId) {
            if (a2 = this.parseExprSubscripts(e3, n2), this.checkExpressionErrors(e3)) return a2;
            for (; this.type.postfix && !this.canInsertSemicolon(); ) {
              var w2 = this.startNodeAt(c2, l2);
              w2.operator = this.value, w2.prefix = false, w2.argument = a2, this.checkLValSimple(a2), this.next(), a2 = this.finishNode(w2, "UpdateExpression");
            }
          } else (n2 || 0 === this.privateNameStack.length) && this.options.checkPrivateFields && this.unexpected(), a2 = this.parsePrivateIdent(), this.type !== O._in && this.unexpected();
          return i2 || !this.eat(O.starstar) ? a2 : t3 ? void this.unexpected(this.lastTokStart) : this.buildBinary(c2, l2, a2, this.parseMaybeUnary(null, false, false, n2), "**", false);
        }, ge.parseExprSubscripts = function(e3, t3) {
          var i2 = this.start, n2 = this.startLoc, a2 = this.parseExprAtom(e3, t3);
          if ("ArrowFunctionExpression" === a2.type && ")" !== this.input.slice(this.lastTokStart, this.lastTokEnd)) return a2;
          var c2 = this.parseSubscripts(a2, i2, n2, false, t3);
          return e3 && "MemberExpression" === c2.type && (e3.parenthesizedAssign >= c2.start && (e3.parenthesizedAssign = -1), e3.parenthesizedBind >= c2.start && (e3.parenthesizedBind = -1), e3.trailingComma >= c2.start && (e3.trailingComma = -1)), c2;
        }, ge.parseSubscripts = function(e3, t3, i2, n2, a2) {
          for (var c2 = this.options.ecmaVersion >= 8 && "Identifier" === e3.type && "async" === e3.name && this.lastTokEnd === e3.end && !this.canInsertSemicolon() && e3.end - e3.start === 5 && this.potentialArrowAt === e3.start, l2 = false; ; ) {
            var y2 = this.parseSubscript(e3, t3, i2, n2, c2, l2, a2);
            if (y2.optional && (l2 = true), y2 === e3 || "ArrowFunctionExpression" === y2.type) {
              if (l2) {
                var E2 = this.startNodeAt(t3, i2);
                E2.expression = y2, y2 = this.finishNode(E2, "ChainExpression");
              }
              return y2;
            }
            e3 = y2;
          }
        }, ge.shouldParseAsyncArrow = function() {
          return !this.canInsertSemicolon() && this.eat(O.arrow);
        }, ge.parseSubscriptAsyncArrow = function(e3, t3, i2, n2) {
          return this.parseArrowExpression(this.startNodeAt(e3, t3), i2, true, n2);
        }, ge.parseSubscript = function(e3, t3, i2, n2, a2, c2, l2) {
          var y2 = this.options.ecmaVersion >= 11, E2 = y2 && this.eat(O.questionDot);
          n2 && E2 && this.raise(this.lastTokStart, "Optional chaining cannot appear in the callee of new expressions");
          var w2 = this.eat(O.bracketL);
          if (w2 || E2 && this.type !== O.parenL && this.type !== O.backQuote || this.eat(O.dot)) {
            var C2 = this.startNodeAt(t3, i2);
            C2.object = e3, w2 ? (C2.property = this.parseExpression(), this.expect(O.bracketR)) : this.type === O.privateId && "Super" !== e3.type ? C2.property = this.parsePrivateIdent() : C2.property = this.parseIdent("never" !== this.options.allowReserved), C2.computed = !!w2, y2 && (C2.optional = E2), e3 = this.finishNode(C2, "MemberExpression");
          } else if (!n2 && this.eat(O.parenL)) {
            var S2 = new acorn_DestructuringErrors(), I2 = this.yieldPos, N2 = this.awaitPos, j2 = this.awaitIdentPos;
            this.yieldPos = 0, this.awaitPos = 0, this.awaitIdentPos = 0;
            var F2 = this.parseExprList(O.parenR, this.options.ecmaVersion >= 8, false, S2);
            if (a2 && !E2 && this.shouldParseAsyncArrow()) return this.checkPatternErrors(S2, false), this.checkYieldAwaitInDefaultParams(), this.awaitIdentPos > 0 && this.raise(this.awaitIdentPos, "Cannot use 'await' as identifier inside an async function"), this.yieldPos = I2, this.awaitPos = N2, this.awaitIdentPos = j2, this.parseSubscriptAsyncArrow(t3, i2, F2, l2);
            this.checkExpressionErrors(S2, true), this.yieldPos = I2 || this.yieldPos, this.awaitPos = N2 || this.awaitPos, this.awaitIdentPos = j2 || this.awaitIdentPos;
            var B2 = this.startNodeAt(t3, i2);
            B2.callee = e3, B2.arguments = F2, y2 && (B2.optional = E2), e3 = this.finishNode(B2, "CallExpression");
          } else if (this.type === O.backQuote) {
            (E2 || c2) && this.raise(this.start, "Optional chaining cannot appear in the tag of tagged template expressions");
            var $2 = this.startNodeAt(t3, i2);
            $2.tag = e3, $2.quasi = this.parseTemplate({ isTagged: true }), e3 = this.finishNode($2, "TaggedTemplateExpression");
          }
          return e3;
        }, ge.parseExprAtom = function(e3, t3, i2) {
          this.type === O.slash && this.readRegexp();
          var n2, a2 = this.potentialArrowAt === this.start;
          switch (this.type) {
            case O._super:
              return this.allowSuper || this.raise(this.start, "'super' keyword outside a method"), n2 = this.startNode(), this.next(), this.type !== O.parenL || this.allowDirectSuper || this.raise(n2.start, "super() call outside constructor of a subclass"), this.type !== O.dot && this.type !== O.bracketL && this.type !== O.parenL && this.unexpected(), this.finishNode(n2, "Super");
            case O._this:
              return n2 = this.startNode(), this.next(), this.finishNode(n2, "ThisExpression");
            case O.name:
              var c2 = this.start, l2 = this.startLoc, y2 = this.containsEsc, E2 = this.parseIdent(false);
              if (this.options.ecmaVersion >= 8 && !y2 && "async" === E2.name && !this.canInsertSemicolon() && this.eat(O._function)) return this.overrideContext(fe.f_expr), this.parseFunction(this.startNodeAt(c2, l2), 0, false, true, t3);
              if (a2 && !this.canInsertSemicolon()) {
                if (this.eat(O.arrow)) return this.parseArrowExpression(this.startNodeAt(c2, l2), [E2], false, t3);
                if (this.options.ecmaVersion >= 8 && "async" === E2.name && this.type === O.name && !y2 && (!this.potentialArrowInForAwait || "of" !== this.value || this.containsEsc)) return E2 = this.parseIdent(false), !this.canInsertSemicolon() && this.eat(O.arrow) || this.unexpected(), this.parseArrowExpression(this.startNodeAt(c2, l2), [E2], true, t3);
              }
              return E2;
            case O.regexp:
              var w2 = this.value;
              return (n2 = this.parseLiteral(w2.value)).regex = { pattern: w2.pattern, flags: w2.flags }, n2;
            case O.num:
            case O.string:
              return this.parseLiteral(this.value);
            case O._null:
            case O._true:
            case O._false:
              return (n2 = this.startNode()).value = this.type === O._null ? null : this.type === O._true, n2.raw = this.type.keyword, this.next(), this.finishNode(n2, "Literal");
            case O.parenL:
              var C2 = this.start, S2 = this.parseParenAndDistinguishExpression(a2, t3);
              return e3 && (e3.parenthesizedAssign < 0 && !this.isSimpleAssignTarget(S2) && (e3.parenthesizedAssign = C2), e3.parenthesizedBind < 0 && (e3.parenthesizedBind = C2)), S2;
            case O.bracketL:
              return n2 = this.startNode(), this.next(), n2.elements = this.parseExprList(O.bracketR, true, true, e3), this.finishNode(n2, "ArrayExpression");
            case O.braceL:
              return this.overrideContext(fe.b_expr), this.parseObj(false, e3);
            case O._function:
              return n2 = this.startNode(), this.next(), this.parseFunction(n2, 0);
            case O._class:
              return this.parseClass(this.startNode(), false);
            case O._new:
              return this.parseNew();
            case O.backQuote:
              return this.parseTemplate();
            case O._import:
              return this.options.ecmaVersion >= 11 ? this.parseExprImport(i2) : this.unexpected();
            default:
              return this.parseExprAtomDefault();
          }
        }, ge.parseExprAtomDefault = function() {
          this.unexpected();
        }, ge.parseExprImport = function(e3) {
          var t3 = this.startNode();
          if (this.containsEsc && this.raiseRecoverable(this.start, "Escape sequence in keyword import"), this.next(), this.type === O.parenL && !e3) return this.parseDynamicImport(t3);
          if (this.type === O.dot) {
            var i2 = this.startNodeAt(t3.start, t3.loc && t3.loc.start);
            return i2.name = "import", t3.meta = this.finishNode(i2, "Identifier"), this.parseImportMeta(t3);
          }
          this.unexpected();
        }, ge.parseDynamicImport = function(e3) {
          if (this.next(), e3.source = this.parseMaybeAssign(), this.options.ecmaVersion >= 16) this.eat(O.parenR) ? e3.options = null : (this.expect(O.comma), this.afterTrailingComma(O.parenR) ? e3.options = null : (e3.options = this.parseMaybeAssign(), this.eat(O.parenR) || (this.expect(O.comma), this.afterTrailingComma(O.parenR) || this.unexpected())));
          else if (!this.eat(O.parenR)) {
            var t3 = this.start;
            this.eat(O.comma) && this.eat(O.parenR) ? this.raiseRecoverable(t3, "Trailing comma is not allowed in import()") : this.unexpected(t3);
          }
          return this.finishNode(e3, "ImportExpression");
        }, ge.parseImportMeta = function(e3) {
          this.next();
          var t3 = this.containsEsc;
          return e3.property = this.parseIdent(true), "meta" !== e3.property.name && this.raiseRecoverable(e3.property.start, "The only valid meta property for import is 'import.meta'"), t3 && this.raiseRecoverable(e3.start, "'import.meta' must not contain escaped characters"), "module" === this.options.sourceType || this.options.allowImportExportEverywhere || this.raiseRecoverable(e3.start, "Cannot use 'import.meta' outside a module"), this.finishNode(e3, "MetaProperty");
        }, ge.parseLiteral = function(e3) {
          var t3 = this.startNode();
          return t3.value = e3, t3.raw = this.input.slice(this.start, this.end), 110 === t3.raw.charCodeAt(t3.raw.length - 1) && (t3.bigint = null != t3.value ? t3.value.toString() : t3.raw.slice(0, -1).replace(/_/g, "")), this.next(), this.finishNode(t3, "Literal");
        }, ge.parseParenExpression = function() {
          this.expect(O.parenL);
          var e3 = this.parseExpression();
          return this.expect(O.parenR), e3;
        }, ge.shouldParseArrow = function(e3) {
          return !this.canInsertSemicolon();
        }, ge.parseParenAndDistinguishExpression = function(e3, t3) {
          var i2, n2 = this.start, a2 = this.startLoc, c2 = this.options.ecmaVersion >= 8;
          if (this.options.ecmaVersion >= 6) {
            this.next();
            var l2, y2 = this.start, E2 = this.startLoc, w2 = [], C2 = true, S2 = false, I2 = new acorn_DestructuringErrors(), N2 = this.yieldPos, j2 = this.awaitPos;
            for (this.yieldPos = 0, this.awaitPos = 0; this.type !== O.parenR; ) {
              if (C2 ? C2 = false : this.expect(O.comma), c2 && this.afterTrailingComma(O.parenR, true)) {
                S2 = true;
                break;
              }
              if (this.type === O.ellipsis) {
                l2 = this.start, w2.push(this.parseParenItem(this.parseRestBinding())), this.type === O.comma && this.raiseRecoverable(this.start, "Comma is not permitted after the rest element");
                break;
              }
              w2.push(this.parseMaybeAssign(false, I2, this.parseParenItem));
            }
            var F2 = this.lastTokEnd, B2 = this.lastTokEndLoc;
            if (this.expect(O.parenR), e3 && this.shouldParseArrow(w2) && this.eat(O.arrow)) return this.checkPatternErrors(I2, false), this.checkYieldAwaitInDefaultParams(), this.yieldPos = N2, this.awaitPos = j2, this.parseParenArrowList(n2, a2, w2, t3);
            w2.length && !S2 || this.unexpected(this.lastTokStart), l2 && this.unexpected(l2), this.checkExpressionErrors(I2, true), this.yieldPos = N2 || this.yieldPos, this.awaitPos = j2 || this.awaitPos, w2.length > 1 ? ((i2 = this.startNodeAt(y2, E2)).expressions = w2, this.finishNodeAt(i2, "SequenceExpression", F2, B2)) : i2 = w2[0];
          } else i2 = this.parseParenExpression();
          if (this.options.preserveParens) {
            var $2 = this.startNodeAt(n2, a2);
            return $2.expression = i2, this.finishNode($2, "ParenthesizedExpression");
          }
          return i2;
        }, ge.parseParenItem = function(e3) {
          return e3;
        }, ge.parseParenArrowList = function(e3, t3, i2, n2) {
          return this.parseArrowExpression(this.startNodeAt(e3, t3), i2, false, n2);
        };
        var xe = [];
        ge.parseNew = function() {
          this.containsEsc && this.raiseRecoverable(this.start, "Escape sequence in keyword new");
          var e3 = this.startNode();
          if (this.next(), this.options.ecmaVersion >= 6 && this.type === O.dot) {
            var t3 = this.startNodeAt(e3.start, e3.loc && e3.loc.start);
            t3.name = "new", e3.meta = this.finishNode(t3, "Identifier"), this.next();
            var i2 = this.containsEsc;
            return e3.property = this.parseIdent(true), "target" !== e3.property.name && this.raiseRecoverable(e3.property.start, "The only valid meta property for new is 'new.target'"), i2 && this.raiseRecoverable(e3.start, "'new.target' must not contain escaped characters"), this.allowNewDotTarget || this.raiseRecoverable(e3.start, "'new.target' can only be used in functions and class static block"), this.finishNode(e3, "MetaProperty");
          }
          var n2 = this.start, a2 = this.startLoc;
          return e3.callee = this.parseSubscripts(this.parseExprAtom(null, false, true), n2, a2, true, false), this.eat(O.parenL) ? e3.arguments = this.parseExprList(O.parenR, this.options.ecmaVersion >= 8, false) : e3.arguments = xe, this.finishNode(e3, "NewExpression");
        }, ge.parseTemplateElement = function(e3) {
          var t3 = e3.isTagged, i2 = this.startNode();
          return this.type === O.invalidTemplate ? (t3 || this.raiseRecoverable(this.start, "Bad escape sequence in untagged template literal"), i2.value = { raw: this.value.replace(/\r\n?/g, "\n"), cooked: null }) : i2.value = { raw: this.input.slice(this.start, this.end).replace(/\r\n?/g, "\n"), cooked: this.value }, this.next(), i2.tail = this.type === O.backQuote, this.finishNode(i2, "TemplateElement");
        }, ge.parseTemplate = function(e3) {
          void 0 === e3 && (e3 = {});
          var t3 = e3.isTagged;
          void 0 === t3 && (t3 = false);
          var i2 = this.startNode();
          this.next(), i2.expressions = [];
          var n2 = this.parseTemplateElement({ isTagged: t3 });
          for (i2.quasis = [n2]; !n2.tail; ) this.type === O.eof && this.raise(this.pos, "Unterminated template literal"), this.expect(O.dollarBraceL), i2.expressions.push(this.parseExpression()), this.expect(O.braceR), i2.quasis.push(n2 = this.parseTemplateElement({ isTagged: t3 }));
          return this.next(), this.finishNode(i2, "TemplateLiteral");
        }, ge.isAsyncProp = function(e3) {
          return !e3.computed && "Identifier" === e3.key.type && "async" === e3.key.name && (this.type === O.name || this.type === O.num || this.type === O.string || this.type === O.bracketL || this.type.keyword || this.options.ecmaVersion >= 9 && this.type === O.star) && !j.test(this.input.slice(this.lastTokEnd, this.start));
        }, ge.parseObj = function(e3, t3) {
          var i2 = this.startNode(), n2 = true, a2 = {};
          for (i2.properties = [], this.next(); !this.eat(O.braceR); ) {
            if (n2) n2 = false;
            else if (this.expect(O.comma), this.options.ecmaVersion >= 5 && this.afterTrailingComma(O.braceR)) break;
            var c2 = this.parseProperty(e3, t3);
            e3 || this.checkPropClash(c2, a2, t3), i2.properties.push(c2);
          }
          return this.finishNode(i2, e3 ? "ObjectPattern" : "ObjectExpression");
        }, ge.parseProperty = function(e3, t3) {
          var i2, n2, a2, c2, l2 = this.startNode();
          if (this.options.ecmaVersion >= 9 && this.eat(O.ellipsis)) return e3 ? (l2.argument = this.parseIdent(false), this.type === O.comma && this.raiseRecoverable(this.start, "Comma is not permitted after the rest element"), this.finishNode(l2, "RestElement")) : (l2.argument = this.parseMaybeAssign(false, t3), this.type === O.comma && t3 && t3.trailingComma < 0 && (t3.trailingComma = this.start), this.finishNode(l2, "SpreadElement"));
          this.options.ecmaVersion >= 6 && (l2.method = false, l2.shorthand = false, (e3 || t3) && (a2 = this.start, c2 = this.startLoc), e3 || (i2 = this.eat(O.star)));
          var y2 = this.containsEsc;
          return this.parsePropertyName(l2), !e3 && !y2 && this.options.ecmaVersion >= 8 && !i2 && this.isAsyncProp(l2) ? (n2 = true, i2 = this.options.ecmaVersion >= 9 && this.eat(O.star), this.parsePropertyName(l2)) : n2 = false, this.parsePropertyValue(l2, e3, i2, n2, a2, c2, t3, y2), this.finishNode(l2, "Property");
        }, ge.parseGetterSetter = function(e3) {
          var t3 = e3.key.name;
          this.parsePropertyName(e3), e3.value = this.parseMethod(false), e3.kind = t3;
          var i2 = "get" === e3.kind ? 0 : 1;
          if (e3.value.params.length !== i2) {
            var n2 = e3.value.start;
            "get" === e3.kind ? this.raiseRecoverable(n2, "getter should have no params") : this.raiseRecoverable(n2, "setter should have exactly one param");
          } else "set" === e3.kind && "RestElement" === e3.value.params[0].type && this.raiseRecoverable(e3.value.params[0].start, "Setter cannot use rest params");
        }, ge.parsePropertyValue = function(e3, t3, i2, n2, a2, c2, l2, y2) {
          (i2 || n2) && this.type === O.colon && this.unexpected(), this.eat(O.colon) ? (e3.value = t3 ? this.parseMaybeDefault(this.start, this.startLoc) : this.parseMaybeAssign(false, l2), e3.kind = "init") : this.options.ecmaVersion >= 6 && this.type === O.parenL ? (t3 && this.unexpected(), e3.method = true, e3.value = this.parseMethod(i2, n2), e3.kind = "init") : t3 || y2 || !(this.options.ecmaVersion >= 5) || e3.computed || "Identifier" !== e3.key.type || "get" !== e3.key.name && "set" !== e3.key.name || this.type === O.comma || this.type === O.braceR || this.type === O.eq ? this.options.ecmaVersion >= 6 && !e3.computed && "Identifier" === e3.key.type ? ((i2 || n2) && this.unexpected(), this.checkUnreserved(e3.key), "await" !== e3.key.name || this.awaitIdentPos || (this.awaitIdentPos = a2), t3 ? e3.value = this.parseMaybeDefault(a2, c2, this.copyNode(e3.key)) : this.type === O.eq && l2 ? (l2.shorthandAssign < 0 && (l2.shorthandAssign = this.start), e3.value = this.parseMaybeDefault(a2, c2, this.copyNode(e3.key))) : e3.value = this.copyNode(e3.key), e3.kind = "init", e3.shorthand = true) : this.unexpected() : ((i2 || n2) && this.unexpected(), this.parseGetterSetter(e3));
        }, ge.parsePropertyName = function(e3) {
          if (this.options.ecmaVersion >= 6) {
            if (this.eat(O.bracketL)) return e3.computed = true, e3.key = this.parseMaybeAssign(), this.expect(O.bracketR), e3.key;
            e3.computed = false;
          }
          return e3.key = this.type === O.num || this.type === O.string ? this.parseExprAtom() : this.parseIdent("never" !== this.options.allowReserved);
        }, ge.initFunction = function(e3) {
          e3.id = null, this.options.ecmaVersion >= 6 && (e3.generator = e3.expression = false), this.options.ecmaVersion >= 8 && (e3.async = false);
        }, ge.parseMethod = function(e3, t3, i2) {
          var n2 = this.startNode(), a2 = this.yieldPos, c2 = this.awaitPos, l2 = this.awaitIdentPos;
          return this.initFunction(n2), this.options.ecmaVersion >= 6 && (n2.generator = e3), this.options.ecmaVersion >= 8 && (n2.async = !!t3), this.yieldPos = 0, this.awaitPos = 0, this.awaitIdentPos = 0, this.enterScope(64 | functionFlags(t3, n2.generator) | (i2 ? 128 : 0)), this.expect(O.parenL), n2.params = this.parseBindingList(O.parenR, false, this.options.ecmaVersion >= 8), this.checkYieldAwaitInDefaultParams(), this.parseFunctionBody(n2, false, true, false), this.yieldPos = a2, this.awaitPos = c2, this.awaitIdentPos = l2, this.finishNode(n2, "FunctionExpression");
        }, ge.parseArrowExpression = function(e3, t3, i2, n2) {
          var a2 = this.yieldPos, c2 = this.awaitPos, l2 = this.awaitIdentPos;
          return this.enterScope(16 | functionFlags(i2, false)), this.initFunction(e3), this.options.ecmaVersion >= 8 && (e3.async = !!i2), this.yieldPos = 0, this.awaitPos = 0, this.awaitIdentPos = 0, e3.params = this.toAssignableList(t3, true), this.parseFunctionBody(e3, true, false, n2), this.yieldPos = a2, this.awaitPos = c2, this.awaitIdentPos = l2, this.finishNode(e3, "ArrowFunctionExpression");
        }, ge.parseFunctionBody = function(e3, t3, i2, n2) {
          var a2 = t3 && this.type !== O.braceL, c2 = this.strict, l2 = false;
          if (a2) e3.body = this.parseMaybeAssign(n2), e3.expression = true, this.checkParams(e3, false);
          else {
            var y2 = this.options.ecmaVersion >= 7 && !this.isSimpleParamList(e3.params);
            c2 && !y2 || (l2 = this.strictDirective(this.end)) && y2 && this.raiseRecoverable(e3.start, "Illegal 'use strict' directive in function with non-simple parameter list");
            var E2 = this.labels;
            this.labels = [], l2 && (this.strict = true), this.checkParams(e3, !c2 && !l2 && !t3 && !i2 && this.isSimpleParamList(e3.params)), this.strict && e3.id && this.checkLValSimple(e3.id, 5), e3.body = this.parseBlock(false, void 0, l2 && !c2), e3.expression = false, this.adaptDirectivePrologue(e3.body.body), this.labels = E2;
          }
          this.exitScope();
        }, ge.isSimpleParamList = function(e3) {
          for (var t3 = 0, i2 = e3; t3 < i2.length; t3 += 1) {
            if ("Identifier" !== i2[t3].type) return false;
          }
          return true;
        }, ge.checkParams = function(e3, t3) {
          for (var i2 = /* @__PURE__ */ Object.create(null), n2 = 0, a2 = e3.params; n2 < a2.length; n2 += 1) {
            var c2 = a2[n2];
            this.checkLValInnerPattern(c2, 1, t3 ? null : i2);
          }
        }, ge.parseExprList = function(e3, t3, i2, n2) {
          for (var a2 = [], c2 = true; !this.eat(e3); ) {
            if (c2) c2 = false;
            else if (this.expect(O.comma), t3 && this.afterTrailingComma(e3)) break;
            var l2 = void 0;
            i2 && this.type === O.comma ? l2 = null : this.type === O.ellipsis ? (l2 = this.parseSpread(n2), n2 && this.type === O.comma && n2.trailingComma < 0 && (n2.trailingComma = this.start)) : l2 = this.parseMaybeAssign(false, n2), a2.push(l2);
          }
          return a2;
        }, ge.checkUnreserved = function(e3) {
          var t3 = e3.start, i2 = e3.end, n2 = e3.name;
          (this.inGenerator && "yield" === n2 && this.raiseRecoverable(t3, "Cannot use 'yield' as identifier inside a generator"), this.inAsync && "await" === n2 && this.raiseRecoverable(t3, "Cannot use 'await' as identifier inside an async function"), this.currentThisScope().flags & se || "arguments" !== n2 || this.raiseRecoverable(t3, "Cannot use 'arguments' in class field initializer"), !this.inClassStaticBlock || "arguments" !== n2 && "await" !== n2 || this.raise(t3, "Cannot use " + n2 + " in class static initialization block"), this.keywords.test(n2) && this.raise(t3, "Unexpected keyword '" + n2 + "'"), this.options.ecmaVersion < 6 && -1 !== this.input.slice(t3, i2).indexOf("\\")) || (this.strict ? this.reservedWordsStrict : this.reservedWords).test(n2) && (this.inAsync || "await" !== n2 || this.raiseRecoverable(t3, "Cannot use keyword 'await' outside an async function"), this.raiseRecoverable(t3, "The keyword '" + n2 + "' is reserved"));
        }, ge.parseIdent = function(e3) {
          var t3 = this.parseIdentNode();
          return this.next(!!e3), this.finishNode(t3, "Identifier"), e3 || (this.checkUnreserved(t3), "await" !== t3.name || this.awaitIdentPos || (this.awaitIdentPos = t3.start)), t3;
        }, ge.parseIdentNode = function() {
          var e3 = this.startNode();
          return this.type === O.name ? e3.name = this.value : this.type.keyword ? (e3.name = this.type.keyword, "class" !== e3.name && "function" !== e3.name || this.lastTokEnd === this.lastTokStart + 1 && 46 === this.input.charCodeAt(this.lastTokStart) || this.context.pop(), this.type = O.name) : this.unexpected(), e3;
        }, ge.parsePrivateIdent = function() {
          var e3 = this.startNode();
          return this.type === O.privateId ? e3.name = this.value : this.unexpected(), this.next(), this.finishNode(e3, "PrivateIdentifier"), this.options.checkPrivateFields && (0 === this.privateNameStack.length ? this.raise(e3.start, "Private field '#" + e3.name + "' must be declared in an enclosing class") : this.privateNameStack[this.privateNameStack.length - 1].used.push(e3)), e3;
        }, ge.parseYield = function(e3) {
          this.yieldPos || (this.yieldPos = this.start);
          var t3 = this.startNode();
          return this.next(), this.type === O.semi || this.canInsertSemicolon() || this.type !== O.star && !this.type.startsExpr ? (t3.delegate = false, t3.argument = null) : (t3.delegate = this.eat(O.star), t3.argument = this.parseMaybeAssign(e3)), this.finishNode(t3, "YieldExpression");
        }, ge.parseAwait = function(e3) {
          this.awaitPos || (this.awaitPos = this.start);
          var t3 = this.startNode();
          return this.next(), t3.argument = this.parseMaybeUnary(null, true, false, e3), this.finishNode(t3, "AwaitExpression");
        };
        var ve = acorn_Parser.prototype;
        ve.raise = function(e3, t3) {
          var i2 = getLineInfo(this.input, e3);
          t3 += " (" + i2.line + ":" + i2.column + ")", this.sourceFile && (t3 += " in " + this.sourceFile);
          var n2 = new SyntaxError(t3);
          throw n2.pos = e3, n2.loc = i2, n2.raisedAt = this.pos, n2;
        }, ve.raiseRecoverable = ve.raise, ve.curPosition = function() {
          if (this.options.locations) return new acorn_Position(this.curLine, this.pos - this.lineStart);
        };
        var ye = acorn_Parser.prototype, acorn_Scope = function(e3) {
          this.flags = e3, this.var = [], this.lexical = [], this.functions = [];
        };
        ye.enterScope = function(e3) {
          this.scopeStack.push(new acorn_Scope(e3));
        }, ye.exitScope = function() {
          this.scopeStack.pop();
        }, ye.treatFunctionsAsVarInScope = function(e3) {
          return 2 & e3.flags || !this.inModule && 1 & e3.flags;
        }, ye.declareName = function(e3, t3, i2) {
          var n2 = false;
          if (2 === t3) {
            var a2 = this.currentScope();
            n2 = a2.lexical.indexOf(e3) > -1 || a2.functions.indexOf(e3) > -1 || a2.var.indexOf(e3) > -1, a2.lexical.push(e3), this.inModule && 1 & a2.flags && delete this.undefinedExports[e3];
          } else if (4 === t3) {
            this.currentScope().lexical.push(e3);
          } else if (3 === t3) {
            var c2 = this.currentScope();
            n2 = this.treatFunctionsAsVar ? c2.lexical.indexOf(e3) > -1 : c2.lexical.indexOf(e3) > -1 || c2.var.indexOf(e3) > -1, c2.functions.push(e3);
          } else for (var l2 = this.scopeStack.length - 1; l2 >= 0; --l2) {
            var y2 = this.scopeStack[l2];
            if (y2.lexical.indexOf(e3) > -1 && !(32 & y2.flags && y2.lexical[0] === e3) || !this.treatFunctionsAsVarInScope(y2) && y2.functions.indexOf(e3) > -1) {
              n2 = true;
              break;
            }
            if (y2.var.push(e3), this.inModule && 1 & y2.flags && delete this.undefinedExports[e3], y2.flags & se) break;
          }
          n2 && this.raiseRecoverable(i2, "Identifier '" + e3 + "' has already been declared");
        }, ye.checkLocalExport = function(e3) {
          -1 === this.scopeStack[0].lexical.indexOf(e3.name) && -1 === this.scopeStack[0].var.indexOf(e3.name) && (this.undefinedExports[e3.name] = e3);
        }, ye.currentScope = function() {
          return this.scopeStack[this.scopeStack.length - 1];
        }, ye.currentVarScope = function() {
          for (var e3 = this.scopeStack.length - 1; ; e3--) {
            var t3 = this.scopeStack[e3];
            if (771 & t3.flags) return t3;
          }
        }, ye.currentThisScope = function() {
          for (var e3 = this.scopeStack.length - 1; ; e3--) {
            var t3 = this.scopeStack[e3];
            if (771 & t3.flags && !(16 & t3.flags)) return t3;
          }
        };
        var acorn_Node = function(e3, t3, i2) {
          this.type = "", this.start = t3, this.end = 0, e3.options.locations && (this.loc = new acorn_SourceLocation(e3, i2)), e3.options.directSourceFile && (this.sourceFile = e3.options.directSourceFile), e3.options.ranges && (this.range = [t3, 0]);
        }, _e = acorn_Parser.prototype;
        function finishNodeAt(e3, t3, i2, n2) {
          return e3.type = t3, e3.end = i2, this.options.locations && (e3.loc.end = n2), this.options.ranges && (e3.range[1] = i2), e3;
        }
        _e.startNode = function() {
          return new acorn_Node(this, this.start, this.startLoc);
        }, _e.startNodeAt = function(e3, t3) {
          return new acorn_Node(this, e3, t3);
        }, _e.finishNode = function(e3, t3) {
          return finishNodeAt.call(this, e3, t3, this.lastTokEnd, this.lastTokEndLoc);
        }, _e.finishNodeAt = function(e3, t3, i2, n2) {
          return finishNodeAt.call(this, e3, t3, i2, n2);
        }, _e.copyNode = function(e3) {
          var t3 = new acorn_Node(this, e3.start, this.startLoc);
          for (var i2 in e3) t3[i2] = e3[i2];
          return t3;
        };
        var Ee = "ASCII ASCII_Hex_Digit AHex Alphabetic Alpha Any Assigned Bidi_Control Bidi_C Bidi_Mirrored Bidi_M Case_Ignorable CI Cased Changes_When_Casefolded CWCF Changes_When_Casemapped CWCM Changes_When_Lowercased CWL Changes_When_NFKC_Casefolded CWKCF Changes_When_Titlecased CWT Changes_When_Uppercased CWU Dash Default_Ignorable_Code_Point DI Deprecated Dep Diacritic Dia Emoji Emoji_Component Emoji_Modifier Emoji_Modifier_Base Emoji_Presentation Extender Ext Grapheme_Base Gr_Base Grapheme_Extend Gr_Ext Hex_Digit Hex IDS_Binary_Operator IDSB IDS_Trinary_Operator IDST ID_Continue IDC ID_Start IDS Ideographic Ideo Join_Control Join_C Logical_Order_Exception LOE Lowercase Lower Math Noncharacter_Code_Point NChar Pattern_Syntax Pat_Syn Pattern_White_Space Pat_WS Quotation_Mark QMark Radical Regional_Indicator RI Sentence_Terminal STerm Soft_Dotted SD Terminal_Punctuation Term Unified_Ideograph UIdeo Uppercase Upper Variation_Selector VS White_Space space XID_Continue XIDC XID_Start XIDS", be = Ee + " Extended_Pictographic", ke = be + " EBase EComp EMod EPres ExtPict", we = { 9: Ee, 10: be, 11: be, 12: ke, 13: ke, 14: ke }, Ce = { 9: "", 10: "", 11: "", 12: "", 13: "", 14: "Basic_Emoji Emoji_Keycap_Sequence RGI_Emoji_Modifier_Sequence RGI_Emoji_Flag_Sequence RGI_Emoji_Tag_Sequence RGI_Emoji_ZWJ_Sequence RGI_Emoji" }, Se = "Cased_Letter LC Close_Punctuation Pe Connector_Punctuation Pc Control Cc cntrl Currency_Symbol Sc Dash_Punctuation Pd Decimal_Number Nd digit Enclosing_Mark Me Final_Punctuation Pf Format Cf Initial_Punctuation Pi Letter L Letter_Number Nl Line_Separator Zl Lowercase_Letter Ll Mark M Combining_Mark Math_Symbol Sm Modifier_Letter Lm Modifier_Symbol Sk Nonspacing_Mark Mn Number N Open_Punctuation Ps Other C Other_Letter Lo Other_Number No Other_Punctuation Po Other_Symbol So Paragraph_Separator Zp Private_Use Co Punctuation P punct Separator Z Space_Separator Zs Spacing_Mark Mc Surrogate Cs Symbol S Titlecase_Letter Lt Unassigned Cn Uppercase_Letter Lu", Ie = "Adlam Adlm Ahom Anatolian_Hieroglyphs Hluw Arabic Arab Armenian Armn Avestan Avst Balinese Bali Bamum Bamu Bassa_Vah Bass Batak Batk Bengali Beng Bhaiksuki Bhks Bopomofo Bopo Brahmi Brah Braille Brai Buginese Bugi Buhid Buhd Canadian_Aboriginal Cans Carian Cari Caucasian_Albanian Aghb Chakma Cakm Cham Cham Cherokee Cher Common Zyyy Coptic Copt Qaac Cuneiform Xsux Cypriot Cprt Cyrillic Cyrl Deseret Dsrt Devanagari Deva Duployan Dupl Egyptian_Hieroglyphs Egyp Elbasan Elba Ethiopic Ethi Georgian Geor Glagolitic Glag Gothic Goth Grantha Gran Greek Grek Gujarati Gujr Gurmukhi Guru Han Hani Hangul Hang Hanunoo Hano Hatran Hatr Hebrew Hebr Hiragana Hira Imperial_Aramaic Armi Inherited Zinh Qaai Inscriptional_Pahlavi Phli Inscriptional_Parthian Prti Javanese Java Kaithi Kthi Kannada Knda Katakana Kana Kayah_Li Kali Kharoshthi Khar Khmer Khmr Khojki Khoj Khudawadi Sind Lao Laoo Latin Latn Lepcha Lepc Limbu Limb Linear_A Lina Linear_B Linb Lisu Lisu Lycian Lyci Lydian Lydi Mahajani Mahj Malayalam Mlym Mandaic Mand Manichaean Mani Marchen Marc Masaram_Gondi Gonm Meetei_Mayek Mtei Mende_Kikakui Mend Meroitic_Cursive Merc Meroitic_Hieroglyphs Mero Miao Plrd Modi Mongolian Mong Mro Mroo Multani Mult Myanmar Mymr Nabataean Nbat New_Tai_Lue Talu Newa Newa Nko Nkoo Nushu Nshu Ogham Ogam Ol_Chiki Olck Old_Hungarian Hung Old_Italic Ital Old_North_Arabian Narb Old_Permic Perm Old_Persian Xpeo Old_South_Arabian Sarb Old_Turkic Orkh Oriya Orya Osage Osge Osmanya Osma Pahawh_Hmong Hmng Palmyrene Palm Pau_Cin_Hau Pauc Phags_Pa Phag Phoenician Phnx Psalter_Pahlavi Phlp Rejang Rjng Runic Runr Samaritan Samr Saurashtra Saur Sharada Shrd Shavian Shaw Siddham Sidd SignWriting Sgnw Sinhala Sinh Sora_Sompeng Sora Soyombo Soyo Sundanese Sund Syloti_Nagri Sylo Syriac Syrc Tagalog Tglg Tagbanwa Tagb Tai_Le Tale Tai_Tham Lana Tai_Viet Tavt Takri Takr Tamil Taml Tangut Tang Telugu Telu Thaana Thaa Thai Thai Tibetan Tibt Tifinagh Tfng Tirhuta Tirh Ugaritic Ugar Vai Vaii Warang_Citi Wara Yi Yiii Zanabazar_Square Zanb", Te = Ie + " Dogra Dogr Gunjala_Gondi Gong Hanifi_Rohingya Rohg Makasar Maka Medefaidrin Medf Old_Sogdian Sogo Sogdian Sogd", Re = Te + " Elymaic Elym Nandinagari Nand Nyiakeng_Puachue_Hmong Hmnp Wancho Wcho", Ae = Re + " Chorasmian Chrs Diak Dives_Akuru Khitan_Small_Script Kits Yezi Yezidi", Le = Ae + " Cypro_Minoan Cpmn Old_Uyghur Ougr Tangsa Tnsa Toto Vithkuqi Vith", Oe = { 9: Ie, 10: Te, 11: Re, 12: Ae, 13: Le, 14: Le + " Berf Beria_Erfe Gara Garay Gukh Gurung_Khema Hrkt Katakana_Or_Hiragana Kawi Kirat_Rai Krai Nag_Mundari Nagm Ol_Onal Onao Sidetic Sidt Sunu Sunuwar Tai_Yo Tayo Todhri Todr Tolong_Siki Tols Tulu_Tigalari Tutg Unknown Zzzz" }, De = {};
        function buildUnicodeData(e3) {
          var t3 = De[e3] = { binary: wordsRegexp(we[e3] + " " + Se), binaryOfStrings: wordsRegexp(Ce[e3]), nonBinary: { General_Category: wordsRegexp(Se), Script: wordsRegexp(Oe[e3]) } };
          t3.nonBinary.Script_Extensions = t3.nonBinary.Script, t3.nonBinary.gc = t3.nonBinary.General_Category, t3.nonBinary.sc = t3.nonBinary.Script, t3.nonBinary.scx = t3.nonBinary.Script_Extensions;
        }
        for (var Ve = 0, Ue = [9, 10, 11, 12, 13, 14]; Ve < Ue.length; Ve += 1) {
          buildUnicodeData(Ue[Ve]);
        }
        var Me = acorn_Parser.prototype, acorn_BranchID = function(e3, t3) {
          this.parent = e3, this.base = t3 || this;
        };
        acorn_BranchID.prototype.separatedFrom = function(e3) {
          for (var t3 = this; t3; t3 = t3.parent) for (var i2 = e3; i2; i2 = i2.parent) if (t3.base === i2.base && t3 !== i2) return true;
          return false;
        }, acorn_BranchID.prototype.sibling = function() {
          return new acorn_BranchID(this.parent, this.base);
        };
        var acorn_RegExpValidationState = function(e3) {
          this.parser = e3, this.validFlags = "gim" + (e3.options.ecmaVersion >= 6 ? "uy" : "") + (e3.options.ecmaVersion >= 9 ? "s" : "") + (e3.options.ecmaVersion >= 13 ? "d" : "") + (e3.options.ecmaVersion >= 15 ? "v" : ""), this.unicodeProperties = De[e3.options.ecmaVersion >= 14 ? 14 : e3.options.ecmaVersion], this.source = "", this.flags = "", this.start = 0, this.switchU = false, this.switchV = false, this.switchN = false, this.pos = 0, this.lastIntValue = 0, this.lastStringValue = "", this.lastAssertionIsQuantifiable = false, this.numCapturingParens = 0, this.maxBackReference = 0, this.groupNames = /* @__PURE__ */ Object.create(null), this.backReferenceNames = [], this.branchID = null;
        };
        function isRegularExpressionModifier(e3) {
          return 105 === e3 || 109 === e3 || 115 === e3;
        }
        function isSyntaxCharacter(e3) {
          return 36 === e3 || e3 >= 40 && e3 <= 43 || 46 === e3 || 63 === e3 || e3 >= 91 && e3 <= 94 || e3 >= 123 && e3 <= 125;
        }
        function isControlLetter(e3) {
          return e3 >= 65 && e3 <= 90 || e3 >= 97 && e3 <= 122;
        }
        acorn_RegExpValidationState.prototype.reset = function(e3, t3, i2) {
          var n2 = -1 !== i2.indexOf("v"), a2 = -1 !== i2.indexOf("u");
          this.start = 0 | e3, this.source = t3 + "", this.flags = i2, n2 && this.parser.options.ecmaVersion >= 15 ? (this.switchU = true, this.switchV = true, this.switchN = true) : (this.switchU = a2 && this.parser.options.ecmaVersion >= 6, this.switchV = false, this.switchN = a2 && this.parser.options.ecmaVersion >= 9);
        }, acorn_RegExpValidationState.prototype.raise = function(e3) {
          this.parser.raiseRecoverable(this.start, "Invalid regular expression: /" + this.source + "/: " + e3);
        }, acorn_RegExpValidationState.prototype.at = function(e3, t3) {
          void 0 === t3 && (t3 = false);
          var i2 = this.source, n2 = i2.length;
          if (e3 >= n2) return -1;
          var a2 = i2.charCodeAt(e3);
          if (!t3 && !this.switchU || a2 <= 55295 || a2 >= 57344 || e3 + 1 >= n2) return a2;
          var c2 = i2.charCodeAt(e3 + 1);
          return c2 >= 56320 && c2 <= 57343 ? (a2 << 10) + c2 - 56613888 : a2;
        }, acorn_RegExpValidationState.prototype.nextIndex = function(e3, t3) {
          void 0 === t3 && (t3 = false);
          var i2 = this.source, n2 = i2.length;
          if (e3 >= n2) return n2;
          var a2, c2 = i2.charCodeAt(e3);
          return !t3 && !this.switchU || c2 <= 55295 || c2 >= 57344 || e3 + 1 >= n2 || (a2 = i2.charCodeAt(e3 + 1)) < 56320 || a2 > 57343 ? e3 + 1 : e3 + 2;
        }, acorn_RegExpValidationState.prototype.current = function(e3) {
          return void 0 === e3 && (e3 = false), this.at(this.pos, e3);
        }, acorn_RegExpValidationState.prototype.lookahead = function(e3) {
          return void 0 === e3 && (e3 = false), this.at(this.nextIndex(this.pos, e3), e3);
        }, acorn_RegExpValidationState.prototype.advance = function(e3) {
          void 0 === e3 && (e3 = false), this.pos = this.nextIndex(this.pos, e3);
        }, acorn_RegExpValidationState.prototype.eat = function(e3, t3) {
          return void 0 === t3 && (t3 = false), this.current(t3) === e3 && (this.advance(t3), true);
        }, acorn_RegExpValidationState.prototype.eatChars = function(e3, t3) {
          void 0 === t3 && (t3 = false);
          for (var i2 = this.pos, n2 = 0, a2 = e3; n2 < a2.length; n2 += 1) {
            var c2 = a2[n2], l2 = this.at(i2, t3);
            if (-1 === l2 || l2 !== c2) return false;
            i2 = this.nextIndex(i2, t3);
          }
          return this.pos = i2, true;
        }, Me.validateRegExpFlags = function(e3) {
          for (var t3 = e3.validFlags, i2 = e3.flags, n2 = false, a2 = false, c2 = 0; c2 < i2.length; c2++) {
            var l2 = i2.charAt(c2);
            -1 === t3.indexOf(l2) && this.raise(e3.start, "Invalid regular expression flag"), i2.indexOf(l2, c2 + 1) > -1 && this.raise(e3.start, "Duplicate regular expression flag"), "u" === l2 && (n2 = true), "v" === l2 && (a2 = true);
          }
          this.options.ecmaVersion >= 15 && n2 && a2 && this.raise(e3.start, "Invalid regular expression flag");
        }, Me.validateRegExpPattern = function(e3) {
          this.regexp_pattern(e3), !e3.switchN && this.options.ecmaVersion >= 9 && (function(e4) {
            for (var t3 in e4) return true;
            return false;
          })(e3.groupNames) && (e3.switchN = true, this.regexp_pattern(e3));
        }, Me.regexp_pattern = function(e3) {
          e3.pos = 0, e3.lastIntValue = 0, e3.lastStringValue = "", e3.lastAssertionIsQuantifiable = false, e3.numCapturingParens = 0, e3.maxBackReference = 0, e3.groupNames = /* @__PURE__ */ Object.create(null), e3.backReferenceNames.length = 0, e3.branchID = null, this.regexp_disjunction(e3), e3.pos !== e3.source.length && (e3.eat(41) && e3.raise("Unmatched ')'"), (e3.eat(93) || e3.eat(125)) && e3.raise("Lone quantifier brackets")), e3.maxBackReference > e3.numCapturingParens && e3.raise("Invalid escape");
          for (var t3 = 0, i2 = e3.backReferenceNames; t3 < i2.length; t3 += 1) {
            var n2 = i2[t3];
            e3.groupNames[n2] || e3.raise("Invalid named capture referenced");
          }
        }, Me.regexp_disjunction = function(e3) {
          var t3 = this.options.ecmaVersion >= 16;
          for (t3 && (e3.branchID = new acorn_BranchID(e3.branchID, null)), this.regexp_alternative(e3); e3.eat(124); ) t3 && (e3.branchID = e3.branchID.sibling()), this.regexp_alternative(e3);
          t3 && (e3.branchID = e3.branchID.parent), this.regexp_eatQuantifier(e3, true) && e3.raise("Nothing to repeat"), e3.eat(123) && e3.raise("Lone quantifier brackets");
        }, Me.regexp_alternative = function(e3) {
          for (; e3.pos < e3.source.length && this.regexp_eatTerm(e3); ) ;
        }, Me.regexp_eatTerm = function(e3) {
          return this.regexp_eatAssertion(e3) ? (e3.lastAssertionIsQuantifiable && this.regexp_eatQuantifier(e3) && e3.switchU && e3.raise("Invalid quantifier"), true) : !!(e3.switchU ? this.regexp_eatAtom(e3) : this.regexp_eatExtendedAtom(e3)) && (this.regexp_eatQuantifier(e3), true);
        }, Me.regexp_eatAssertion = function(e3) {
          var t3 = e3.pos;
          if (e3.lastAssertionIsQuantifiable = false, e3.eat(94) || e3.eat(36)) return true;
          if (e3.eat(92)) {
            if (e3.eat(66) || e3.eat(98)) return true;
            e3.pos = t3;
          }
          if (e3.eat(40) && e3.eat(63)) {
            var i2 = false;
            if (this.options.ecmaVersion >= 9 && (i2 = e3.eat(60)), e3.eat(61) || e3.eat(33)) return this.regexp_disjunction(e3), e3.eat(41) || e3.raise("Unterminated group"), e3.lastAssertionIsQuantifiable = !i2, true;
          }
          return e3.pos = t3, false;
        }, Me.regexp_eatQuantifier = function(e3, t3) {
          return void 0 === t3 && (t3 = false), !!this.regexp_eatQuantifierPrefix(e3, t3) && (e3.eat(63), true);
        }, Me.regexp_eatQuantifierPrefix = function(e3, t3) {
          return e3.eat(42) || e3.eat(43) || e3.eat(63) || this.regexp_eatBracedQuantifier(e3, t3);
        }, Me.regexp_eatBracedQuantifier = function(e3, t3) {
          var i2 = e3.pos;
          if (e3.eat(123)) {
            var n2 = 0, a2 = -1;
            if (this.regexp_eatDecimalDigits(e3) && (n2 = e3.lastIntValue, e3.eat(44) && this.regexp_eatDecimalDigits(e3) && (a2 = e3.lastIntValue), e3.eat(125))) return -1 !== a2 && a2 < n2 && !t3 && e3.raise("numbers out of order in {} quantifier"), true;
            e3.switchU && !t3 && e3.raise("Incomplete quantifier"), e3.pos = i2;
          }
          return false;
        }, Me.regexp_eatAtom = function(e3) {
          return this.regexp_eatPatternCharacters(e3) || e3.eat(46) || this.regexp_eatReverseSolidusAtomEscape(e3) || this.regexp_eatCharacterClass(e3) || this.regexp_eatUncapturingGroup(e3) || this.regexp_eatCapturingGroup(e3);
        }, Me.regexp_eatReverseSolidusAtomEscape = function(e3) {
          var t3 = e3.pos;
          if (e3.eat(92)) {
            if (this.regexp_eatAtomEscape(e3)) return true;
            e3.pos = t3;
          }
          return false;
        }, Me.regexp_eatUncapturingGroup = function(e3) {
          var t3 = e3.pos;
          if (e3.eat(40)) {
            if (e3.eat(63)) {
              if (this.options.ecmaVersion >= 16) {
                var i2 = this.regexp_eatModifiers(e3), n2 = e3.eat(45);
                if (i2 || n2) {
                  for (var a2 = 0; a2 < i2.length; a2++) {
                    var c2 = i2.charAt(a2);
                    i2.indexOf(c2, a2 + 1) > -1 && e3.raise("Duplicate regular expression modifiers");
                  }
                  if (n2) {
                    var l2 = this.regexp_eatModifiers(e3);
                    i2 || l2 || 58 !== e3.current() || e3.raise("Invalid regular expression modifiers");
                    for (var y2 = 0; y2 < l2.length; y2++) {
                      var E2 = l2.charAt(y2);
                      (l2.indexOf(E2, y2 + 1) > -1 || i2.indexOf(E2) > -1) && e3.raise("Duplicate regular expression modifiers");
                    }
                  }
                }
              }
              if (e3.eat(58)) {
                if (this.regexp_disjunction(e3), e3.eat(41)) return true;
                e3.raise("Unterminated group");
              }
            }
            e3.pos = t3;
          }
          return false;
        }, Me.regexp_eatCapturingGroup = function(e3) {
          if (e3.eat(40)) {
            if (this.options.ecmaVersion >= 9 ? this.regexp_groupSpecifier(e3) : 63 === e3.current() && e3.raise("Invalid group"), this.regexp_disjunction(e3), e3.eat(41)) return e3.numCapturingParens += 1, true;
            e3.raise("Unterminated group");
          }
          return false;
        }, Me.regexp_eatModifiers = function(e3) {
          for (var t3 = "", i2 = 0; -1 !== (i2 = e3.current()) && isRegularExpressionModifier(i2); ) t3 += codePointToString(i2), e3.advance();
          return t3;
        }, Me.regexp_eatExtendedAtom = function(e3) {
          return e3.eat(46) || this.regexp_eatReverseSolidusAtomEscape(e3) || this.regexp_eatCharacterClass(e3) || this.regexp_eatUncapturingGroup(e3) || this.regexp_eatCapturingGroup(e3) || this.regexp_eatInvalidBracedQuantifier(e3) || this.regexp_eatExtendedPatternCharacter(e3);
        }, Me.regexp_eatInvalidBracedQuantifier = function(e3) {
          return this.regexp_eatBracedQuantifier(e3, true) && e3.raise("Nothing to repeat"), false;
        }, Me.regexp_eatSyntaxCharacter = function(e3) {
          var t3 = e3.current();
          return !!isSyntaxCharacter(t3) && (e3.lastIntValue = t3, e3.advance(), true);
        }, Me.regexp_eatPatternCharacters = function(e3) {
          for (var t3 = e3.pos, i2 = 0; -1 !== (i2 = e3.current()) && !isSyntaxCharacter(i2); ) e3.advance();
          return e3.pos !== t3;
        }, Me.regexp_eatExtendedPatternCharacter = function(e3) {
          var t3 = e3.current();
          return !(-1 === t3 || 36 === t3 || t3 >= 40 && t3 <= 43 || 46 === t3 || 63 === t3 || 91 === t3 || 94 === t3 || 124 === t3) && (e3.advance(), true);
        }, Me.regexp_groupSpecifier = function(e3) {
          if (e3.eat(63)) {
            this.regexp_eatGroupName(e3) || e3.raise("Invalid group");
            var t3 = this.options.ecmaVersion >= 16, i2 = e3.groupNames[e3.lastStringValue];
            if (i2) if (t3) for (var n2 = 0, a2 = i2; n2 < a2.length; n2 += 1) {
              a2[n2].separatedFrom(e3.branchID) || e3.raise("Duplicate capture group name");
            }
            else e3.raise("Duplicate capture group name");
            t3 ? (i2 || (e3.groupNames[e3.lastStringValue] = [])).push(e3.branchID) : e3.groupNames[e3.lastStringValue] = true;
          }
        }, Me.regexp_eatGroupName = function(e3) {
          if (e3.lastStringValue = "", e3.eat(60)) {
            if (this.regexp_eatRegExpIdentifierName(e3) && e3.eat(62)) return true;
            e3.raise("Invalid capture group name");
          }
          return false;
        }, Me.regexp_eatRegExpIdentifierName = function(e3) {
          if (e3.lastStringValue = "", this.regexp_eatRegExpIdentifierStart(e3)) {
            for (e3.lastStringValue += codePointToString(e3.lastIntValue); this.regexp_eatRegExpIdentifierPart(e3); ) e3.lastStringValue += codePointToString(e3.lastIntValue);
            return true;
          }
          return false;
        }, Me.regexp_eatRegExpIdentifierStart = function(e3) {
          var t3 = e3.pos, i2 = this.options.ecmaVersion >= 11, n2 = e3.current(i2);
          return e3.advance(i2), 92 === n2 && this.regexp_eatRegExpUnicodeEscapeSequence(e3, i2) && (n2 = e3.lastIntValue), (function(e4) {
            return isIdentifierStart(e4, true) || 36 === e4 || 95 === e4;
          })(n2) ? (e3.lastIntValue = n2, true) : (e3.pos = t3, false);
        }, Me.regexp_eatRegExpIdentifierPart = function(e3) {
          var t3 = e3.pos, i2 = this.options.ecmaVersion >= 11, n2 = e3.current(i2);
          return e3.advance(i2), 92 === n2 && this.regexp_eatRegExpUnicodeEscapeSequence(e3, i2) && (n2 = e3.lastIntValue), (function(e4) {
            return isIdentifierChar(e4, true) || 36 === e4 || 95 === e4 || 8204 === e4 || 8205 === e4;
          })(n2) ? (e3.lastIntValue = n2, true) : (e3.pos = t3, false);
        }, Me.regexp_eatAtomEscape = function(e3) {
          return !!(this.regexp_eatBackReference(e3) || this.regexp_eatCharacterClassEscape(e3) || this.regexp_eatCharacterEscape(e3) || e3.switchN && this.regexp_eatKGroupName(e3)) || (e3.switchU && (99 === e3.current() && e3.raise("Invalid unicode escape"), e3.raise("Invalid escape")), false);
        }, Me.regexp_eatBackReference = function(e3) {
          var t3 = e3.pos;
          if (this.regexp_eatDecimalEscape(e3)) {
            var i2 = e3.lastIntValue;
            if (e3.switchU) return i2 > e3.maxBackReference && (e3.maxBackReference = i2), true;
            if (i2 <= e3.numCapturingParens) return true;
            e3.pos = t3;
          }
          return false;
        }, Me.regexp_eatKGroupName = function(e3) {
          if (e3.eat(107)) {
            if (this.regexp_eatGroupName(e3)) return e3.backReferenceNames.push(e3.lastStringValue), true;
            e3.raise("Invalid named reference");
          }
          return false;
        }, Me.regexp_eatCharacterEscape = function(e3) {
          return this.regexp_eatControlEscape(e3) || this.regexp_eatCControlLetter(e3) || this.regexp_eatZero(e3) || this.regexp_eatHexEscapeSequence(e3) || this.regexp_eatRegExpUnicodeEscapeSequence(e3, false) || !e3.switchU && this.regexp_eatLegacyOctalEscapeSequence(e3) || this.regexp_eatIdentityEscape(e3);
        }, Me.regexp_eatCControlLetter = function(e3) {
          var t3 = e3.pos;
          if (e3.eat(99)) {
            if (this.regexp_eatControlLetter(e3)) return true;
            e3.pos = t3;
          }
          return false;
        }, Me.regexp_eatZero = function(e3) {
          return 48 === e3.current() && !isDecimalDigit(e3.lookahead()) && (e3.lastIntValue = 0, e3.advance(), true);
        }, Me.regexp_eatControlEscape = function(e3) {
          var t3 = e3.current();
          return 116 === t3 ? (e3.lastIntValue = 9, e3.advance(), true) : 110 === t3 ? (e3.lastIntValue = 10, e3.advance(), true) : 118 === t3 ? (e3.lastIntValue = 11, e3.advance(), true) : 102 === t3 ? (e3.lastIntValue = 12, e3.advance(), true) : 114 === t3 && (e3.lastIntValue = 13, e3.advance(), true);
        }, Me.regexp_eatControlLetter = function(e3) {
          var t3 = e3.current();
          return !!isControlLetter(t3) && (e3.lastIntValue = t3 % 32, e3.advance(), true);
        }, Me.regexp_eatRegExpUnicodeEscapeSequence = function(e3, t3) {
          void 0 === t3 && (t3 = false);
          var i2, n2 = e3.pos, a2 = t3 || e3.switchU;
          if (e3.eat(117)) {
            if (this.regexp_eatFixedHexDigits(e3, 4)) {
              var c2 = e3.lastIntValue;
              if (a2 && c2 >= 55296 && c2 <= 56319) {
                var l2 = e3.pos;
                if (e3.eat(92) && e3.eat(117) && this.regexp_eatFixedHexDigits(e3, 4)) {
                  var y2 = e3.lastIntValue;
                  if (y2 >= 56320 && y2 <= 57343) return e3.lastIntValue = 1024 * (c2 - 55296) + (y2 - 56320) + 65536, true;
                }
                e3.pos = l2, e3.lastIntValue = c2;
              }
              return true;
            }
            if (a2 && e3.eat(123) && this.regexp_eatHexDigits(e3) && e3.eat(125) && ((i2 = e3.lastIntValue) >= 0 && i2 <= 1114111)) return true;
            a2 && e3.raise("Invalid unicode escape"), e3.pos = n2;
          }
          return false;
        }, Me.regexp_eatIdentityEscape = function(e3) {
          if (e3.switchU) return !!this.regexp_eatSyntaxCharacter(e3) || !!e3.eat(47) && (e3.lastIntValue = 47, true);
          var t3 = e3.current();
          return !(99 === t3 || e3.switchN && 107 === t3) && (e3.lastIntValue = t3, e3.advance(), true);
        }, Me.regexp_eatDecimalEscape = function(e3) {
          e3.lastIntValue = 0;
          var t3 = e3.current();
          if (t3 >= 49 && t3 <= 57) {
            do {
              e3.lastIntValue = 10 * e3.lastIntValue + (t3 - 48), e3.advance();
            } while ((t3 = e3.current()) >= 48 && t3 <= 57);
            return true;
          }
          return false;
        };
        function isUnicodePropertyNameCharacter(e3) {
          return isControlLetter(e3) || 95 === e3;
        }
        function isUnicodePropertyValueCharacter(e3) {
          return isUnicodePropertyNameCharacter(e3) || isDecimalDigit(e3);
        }
        function isDecimalDigit(e3) {
          return e3 >= 48 && e3 <= 57;
        }
        function isHexDigit(e3) {
          return e3 >= 48 && e3 <= 57 || e3 >= 65 && e3 <= 70 || e3 >= 97 && e3 <= 102;
        }
        function hexToInt(e3) {
          return e3 >= 65 && e3 <= 70 ? e3 - 65 + 10 : e3 >= 97 && e3 <= 102 ? e3 - 97 + 10 : e3 - 48;
        }
        function isOctalDigit(e3) {
          return e3 >= 48 && e3 <= 55;
        }
        Me.regexp_eatCharacterClassEscape = function(e3) {
          var t3 = e3.current();
          if (/* @__PURE__ */ (function(e4) {
            return 100 === e4 || 68 === e4 || 115 === e4 || 83 === e4 || 119 === e4 || 87 === e4;
          })(t3)) return e3.lastIntValue = -1, e3.advance(), 1;
          var i2 = false;
          if (e3.switchU && this.options.ecmaVersion >= 9 && ((i2 = 80 === t3) || 112 === t3)) {
            var n2;
            if (e3.lastIntValue = -1, e3.advance(), e3.eat(123) && (n2 = this.regexp_eatUnicodePropertyValueExpression(e3)) && e3.eat(125)) return i2 && 2 === n2 && e3.raise("Invalid property name"), n2;
            e3.raise("Invalid property name");
          }
          return 0;
        }, Me.regexp_eatUnicodePropertyValueExpression = function(e3) {
          var t3 = e3.pos;
          if (this.regexp_eatUnicodePropertyName(e3) && e3.eat(61)) {
            var i2 = e3.lastStringValue;
            if (this.regexp_eatUnicodePropertyValue(e3)) {
              var n2 = e3.lastStringValue;
              return this.regexp_validateUnicodePropertyNameAndValue(e3, i2, n2), 1;
            }
          }
          if (e3.pos = t3, this.regexp_eatLoneUnicodePropertyNameOrValue(e3)) {
            var a2 = e3.lastStringValue;
            return this.regexp_validateUnicodePropertyNameOrValue(e3, a2);
          }
          return 0;
        }, Me.regexp_validateUnicodePropertyNameAndValue = function(e3, t3, i2) {
          H(e3.unicodeProperties.nonBinary, t3) || e3.raise("Invalid property name"), e3.unicodeProperties.nonBinary[t3].test(i2) || e3.raise("Invalid property value");
        }, Me.regexp_validateUnicodePropertyNameOrValue = function(e3, t3) {
          return e3.unicodeProperties.binary.test(t3) ? 1 : e3.switchV && e3.unicodeProperties.binaryOfStrings.test(t3) ? 2 : void e3.raise("Invalid property name");
        }, Me.regexp_eatUnicodePropertyName = function(e3) {
          var t3 = 0;
          for (e3.lastStringValue = ""; isUnicodePropertyNameCharacter(t3 = e3.current()); ) e3.lastStringValue += codePointToString(t3), e3.advance();
          return "" !== e3.lastStringValue;
        }, Me.regexp_eatUnicodePropertyValue = function(e3) {
          var t3 = 0;
          for (e3.lastStringValue = ""; isUnicodePropertyValueCharacter(t3 = e3.current()); ) e3.lastStringValue += codePointToString(t3), e3.advance();
          return "" !== e3.lastStringValue;
        }, Me.regexp_eatLoneUnicodePropertyNameOrValue = function(e3) {
          return this.regexp_eatUnicodePropertyValue(e3);
        }, Me.regexp_eatCharacterClass = function(e3) {
          if (e3.eat(91)) {
            var t3 = e3.eat(94), i2 = this.regexp_classContents(e3);
            return e3.eat(93) || e3.raise("Unterminated character class"), t3 && 2 === i2 && e3.raise("Negated character class may contain strings"), true;
          }
          return false;
        }, Me.regexp_classContents = function(e3) {
          return 93 === e3.current() ? 1 : e3.switchV ? this.regexp_classSetExpression(e3) : (this.regexp_nonEmptyClassRanges(e3), 1);
        }, Me.regexp_nonEmptyClassRanges = function(e3) {
          for (; this.regexp_eatClassAtom(e3); ) {
            var t3 = e3.lastIntValue;
            if (e3.eat(45) && this.regexp_eatClassAtom(e3)) {
              var i2 = e3.lastIntValue;
              !e3.switchU || -1 !== t3 && -1 !== i2 || e3.raise("Invalid character class"), -1 !== t3 && -1 !== i2 && t3 > i2 && e3.raise("Range out of order in character class");
            }
          }
        }, Me.regexp_eatClassAtom = function(e3) {
          var t3 = e3.pos;
          if (e3.eat(92)) {
            if (this.regexp_eatClassEscape(e3)) return true;
            if (e3.switchU) {
              var i2 = e3.current();
              (99 === i2 || isOctalDigit(i2)) && e3.raise("Invalid class escape"), e3.raise("Invalid escape");
            }
            e3.pos = t3;
          }
          var n2 = e3.current();
          return 93 !== n2 && (e3.lastIntValue = n2, e3.advance(), true);
        }, Me.regexp_eatClassEscape = function(e3) {
          var t3 = e3.pos;
          if (e3.eat(98)) return e3.lastIntValue = 8, true;
          if (e3.switchU && e3.eat(45)) return e3.lastIntValue = 45, true;
          if (!e3.switchU && e3.eat(99)) {
            if (this.regexp_eatClassControlLetter(e3)) return true;
            e3.pos = t3;
          }
          return this.regexp_eatCharacterClassEscape(e3) || this.regexp_eatCharacterEscape(e3);
        }, Me.regexp_classSetExpression = function(e3) {
          var t3, i2 = 1;
          if (this.regexp_eatClassSetRange(e3)) ;
          else if (t3 = this.regexp_eatClassSetOperand(e3)) {
            2 === t3 && (i2 = 2);
            for (var n2 = e3.pos; e3.eatChars([38, 38]); ) 38 !== e3.current() && (t3 = this.regexp_eatClassSetOperand(e3)) ? 2 !== t3 && (i2 = 1) : e3.raise("Invalid character in character class");
            if (n2 !== e3.pos) return i2;
            for (; e3.eatChars([45, 45]); ) this.regexp_eatClassSetOperand(e3) || e3.raise("Invalid character in character class");
            if (n2 !== e3.pos) return i2;
          } else e3.raise("Invalid character in character class");
          for (; ; ) if (!this.regexp_eatClassSetRange(e3)) {
            if (!(t3 = this.regexp_eatClassSetOperand(e3))) return i2;
            2 === t3 && (i2 = 2);
          }
        }, Me.regexp_eatClassSetRange = function(e3) {
          var t3 = e3.pos;
          if (this.regexp_eatClassSetCharacter(e3)) {
            var i2 = e3.lastIntValue;
            if (e3.eat(45) && this.regexp_eatClassSetCharacter(e3)) {
              var n2 = e3.lastIntValue;
              return -1 !== i2 && -1 !== n2 && i2 > n2 && e3.raise("Range out of order in character class"), true;
            }
            e3.pos = t3;
          }
          return false;
        }, Me.regexp_eatClassSetOperand = function(e3) {
          return this.regexp_eatClassSetCharacter(e3) ? 1 : this.regexp_eatClassStringDisjunction(e3) || this.regexp_eatNestedClass(e3);
        }, Me.regexp_eatNestedClass = function(e3) {
          var t3 = e3.pos;
          if (e3.eat(91)) {
            var i2 = e3.eat(94), n2 = this.regexp_classContents(e3);
            if (e3.eat(93)) return i2 && 2 === n2 && e3.raise("Negated character class may contain strings"), n2;
            e3.pos = t3;
          }
          if (e3.eat(92)) {
            var a2 = this.regexp_eatCharacterClassEscape(e3);
            if (a2) return a2;
            e3.pos = t3;
          }
          return null;
        }, Me.regexp_eatClassStringDisjunction = function(e3) {
          var t3 = e3.pos;
          if (e3.eatChars([92, 113])) {
            if (e3.eat(123)) {
              var i2 = this.regexp_classStringDisjunctionContents(e3);
              if (e3.eat(125)) return i2;
            } else e3.raise("Invalid escape");
            e3.pos = t3;
          }
          return null;
        }, Me.regexp_classStringDisjunctionContents = function(e3) {
          for (var t3 = this.regexp_classString(e3); e3.eat(124); ) 2 === this.regexp_classString(e3) && (t3 = 2);
          return t3;
        }, Me.regexp_classString = function(e3) {
          for (var t3 = 0; this.regexp_eatClassSetCharacter(e3); ) t3++;
          return 1 === t3 ? 1 : 2;
        }, Me.regexp_eatClassSetCharacter = function(e3) {
          var t3 = e3.pos;
          if (e3.eat(92)) return !(!this.regexp_eatCharacterEscape(e3) && !this.regexp_eatClassSetReservedPunctuator(e3)) || (e3.eat(98) ? (e3.lastIntValue = 8, true) : (e3.pos = t3, false));
          var i2 = e3.current();
          return !(i2 < 0 || i2 === e3.lookahead() && (function(e4) {
            return 33 === e4 || e4 >= 35 && e4 <= 38 || e4 >= 42 && e4 <= 44 || 46 === e4 || e4 >= 58 && e4 <= 64 || 94 === e4 || 96 === e4 || 126 === e4;
          })(i2)) && (!(function(e4) {
            return 40 === e4 || 41 === e4 || 45 === e4 || 47 === e4 || e4 >= 91 && e4 <= 93 || e4 >= 123 && e4 <= 125;
          })(i2) && (e3.advance(), e3.lastIntValue = i2, true));
        }, Me.regexp_eatClassSetReservedPunctuator = function(e3) {
          var t3 = e3.current();
          return !!(function(e4) {
            return 33 === e4 || 35 === e4 || 37 === e4 || 38 === e4 || 44 === e4 || 45 === e4 || e4 >= 58 && e4 <= 62 || 64 === e4 || 96 === e4 || 126 === e4;
          })(t3) && (e3.lastIntValue = t3, e3.advance(), true);
        }, Me.regexp_eatClassControlLetter = function(e3) {
          var t3 = e3.current();
          return !(!isDecimalDigit(t3) && 95 !== t3) && (e3.lastIntValue = t3 % 32, e3.advance(), true);
        }, Me.regexp_eatHexEscapeSequence = function(e3) {
          var t3 = e3.pos;
          if (e3.eat(120)) {
            if (this.regexp_eatFixedHexDigits(e3, 2)) return true;
            e3.switchU && e3.raise("Invalid escape"), e3.pos = t3;
          }
          return false;
        }, Me.regexp_eatDecimalDigits = function(e3) {
          var t3 = e3.pos, i2 = 0;
          for (e3.lastIntValue = 0; isDecimalDigit(i2 = e3.current()); ) e3.lastIntValue = 10 * e3.lastIntValue + (i2 - 48), e3.advance();
          return e3.pos !== t3;
        }, Me.regexp_eatHexDigits = function(e3) {
          var t3 = e3.pos, i2 = 0;
          for (e3.lastIntValue = 0; isHexDigit(i2 = e3.current()); ) e3.lastIntValue = 16 * e3.lastIntValue + hexToInt(i2), e3.advance();
          return e3.pos !== t3;
        }, Me.regexp_eatLegacyOctalEscapeSequence = function(e3) {
          if (this.regexp_eatOctalDigit(e3)) {
            var t3 = e3.lastIntValue;
            if (this.regexp_eatOctalDigit(e3)) {
              var i2 = e3.lastIntValue;
              t3 <= 3 && this.regexp_eatOctalDigit(e3) ? e3.lastIntValue = 64 * t3 + 8 * i2 + e3.lastIntValue : e3.lastIntValue = 8 * t3 + i2;
            } else e3.lastIntValue = t3;
            return true;
          }
          return false;
        }, Me.regexp_eatOctalDigit = function(e3) {
          var t3 = e3.current();
          return isOctalDigit(t3) ? (e3.lastIntValue = t3 - 48, e3.advance(), true) : (e3.lastIntValue = 0, false);
        }, Me.regexp_eatFixedHexDigits = function(e3, t3) {
          var i2 = e3.pos;
          e3.lastIntValue = 0;
          for (var n2 = 0; n2 < t3; ++n2) {
            var a2 = e3.current();
            if (!isHexDigit(a2)) return e3.pos = i2, false;
            e3.lastIntValue = 16 * e3.lastIntValue + hexToInt(a2), e3.advance();
          }
          return true;
        };
        var acorn_Token = function(e3) {
          this.type = e3.type, this.value = e3.value, this.start = e3.start, this.end = e3.end, e3.options.locations && (this.loc = new acorn_SourceLocation(e3, e3.startLoc, e3.endLoc)), e3.options.ranges && (this.range = [e3.start, e3.end]);
        }, je = acorn_Parser.prototype;
        function stringToBigInt(e3) {
          return "function" != typeof BigInt ? null : BigInt(e3.replace(/_/g, ""));
        }
        je.next = function(e3) {
          !e3 && this.type.keyword && this.containsEsc && this.raiseRecoverable(this.start, "Escape sequence in keyword " + this.type.keyword), this.options.onToken && this.options.onToken(new acorn_Token(this)), this.lastTokEnd = this.end, this.lastTokStart = this.start, this.lastTokEndLoc = this.endLoc, this.lastTokStartLoc = this.startLoc, this.nextToken();
        }, je.getToken = function() {
          return this.next(), new acorn_Token(this);
        }, "undefined" != typeof Symbol && (je[Symbol.iterator] = function() {
          var e3 = this;
          return { next: function() {
            var t3 = e3.getToken();
            return { done: t3.type === O.eof, value: t3 };
          } };
        }), je.nextToken = function() {
          var e3 = this.curContext();
          return e3 && e3.preserveSpace || this.skipSpace(), this.start = this.pos, this.options.locations && (this.startLoc = this.curPosition()), this.pos >= this.input.length ? this.finishToken(O.eof) : e3.override ? e3.override(this) : void this.readToken(this.fullCharCodeAtPos());
        }, je.readToken = function(e3) {
          return isIdentifierStart(e3, this.options.ecmaVersion >= 6) || 92 === e3 ? this.readWord() : this.getTokenFromCode(e3);
        }, je.fullCharCodeAt = function(e3) {
          var t3 = this.input.charCodeAt(e3);
          if (t3 <= 55295 || t3 >= 56320) return t3;
          var i2 = this.input.charCodeAt(e3 + 1);
          return i2 <= 56319 || i2 >= 57344 ? t3 : (t3 << 10) + i2 - 56613888;
        }, je.fullCharCodeAtPos = function() {
          return this.fullCharCodeAt(this.pos);
        }, je.skipBlockComment = function() {
          var e3 = this.options.onComment && this.curPosition(), t3 = this.pos, i2 = this.input.indexOf("*/", this.pos += 2);
          if (-1 === i2 && this.raise(this.pos - 2, "Unterminated comment"), this.pos = i2 + 2, this.options.locations) for (var n2 = void 0, a2 = t3; (n2 = nextLineBreak(this.input, a2, this.pos)) > -1; ) ++this.curLine, a2 = this.lineStart = n2;
          this.options.onComment && this.options.onComment(true, this.input.slice(t3 + 2, i2), t3, this.pos, e3, this.curPosition());
        }, je.skipLineComment = function(e3) {
          for (var t3 = this.pos, i2 = this.options.onComment && this.curPosition(), n2 = this.input.charCodeAt(this.pos += e3); this.pos < this.input.length && !isNewLine(n2); ) n2 = this.input.charCodeAt(++this.pos);
          this.options.onComment && this.options.onComment(false, this.input.slice(t3 + e3, this.pos), t3, this.pos, i2, this.curPosition());
        }, je.skipSpace = function() {
          e: for (; this.pos < this.input.length; ) {
            var e3 = this.input.charCodeAt(this.pos);
            switch (e3) {
              case 32:
              case 160:
                ++this.pos;
                break;
              case 13:
                10 === this.input.charCodeAt(this.pos + 1) && ++this.pos;
              case 10:
              case 8232:
              case 8233:
                ++this.pos, this.options.locations && (++this.curLine, this.lineStart = this.pos);
                break;
              case 47:
                switch (this.input.charCodeAt(this.pos + 1)) {
                  case 42:
                    this.skipBlockComment();
                    break;
                  case 47:
                    this.skipLineComment(2);
                    break;
                  default:
                    break e;
                }
                break;
              default:
                if (!(e3 > 8 && e3 < 14 || e3 >= 5760 && B.test(String.fromCharCode(e3)))) break e;
                ++this.pos;
            }
          }
        }, je.finishToken = function(e3, t3) {
          this.end = this.pos, this.options.locations && (this.endLoc = this.curPosition());
          var i2 = this.type;
          this.type = e3, this.value = t3, this.updateContext(i2);
        }, je.readToken_dot = function() {
          var e3 = this.input.charCodeAt(this.pos + 1);
          if (e3 >= 48 && e3 <= 57) return this.readNumber(true);
          var t3 = this.input.charCodeAt(this.pos + 2);
          return this.options.ecmaVersion >= 6 && 46 === e3 && 46 === t3 ? (this.pos += 3, this.finishToken(O.ellipsis)) : (++this.pos, this.finishToken(O.dot));
        }, je.readToken_slash = function() {
          var e3 = this.input.charCodeAt(this.pos + 1);
          return this.exprAllowed ? (++this.pos, this.readRegexp()) : 61 === e3 ? this.finishOp(O.assign, 2) : this.finishOp(O.slash, 1);
        }, je.readToken_mult_modulo_exp = function(e3) {
          var t3 = this.input.charCodeAt(this.pos + 1), i2 = 1, n2 = 42 === e3 ? O.star : O.modulo;
          return this.options.ecmaVersion >= 7 && 42 === e3 && 42 === t3 && (++i2, n2 = O.starstar, t3 = this.input.charCodeAt(this.pos + 2)), 61 === t3 ? this.finishOp(O.assign, i2 + 1) : this.finishOp(n2, i2);
        }, je.readToken_pipe_amp = function(e3) {
          var t3 = this.input.charCodeAt(this.pos + 1);
          if (t3 === e3) {
            if (this.options.ecmaVersion >= 12) {
              if (61 === this.input.charCodeAt(this.pos + 2)) return this.finishOp(O.assign, 3);
            }
            return this.finishOp(124 === e3 ? O.logicalOR : O.logicalAND, 2);
          }
          return 61 === t3 ? this.finishOp(O.assign, 2) : this.finishOp(124 === e3 ? O.bitwiseOR : O.bitwiseAND, 1);
        }, je.readToken_caret = function() {
          return 61 === this.input.charCodeAt(this.pos + 1) ? this.finishOp(O.assign, 2) : this.finishOp(O.bitwiseXOR, 1);
        }, je.readToken_plus_min = function(e3) {
          var t3 = this.input.charCodeAt(this.pos + 1);
          return t3 === e3 ? 45 !== t3 || this.inModule || 62 !== this.input.charCodeAt(this.pos + 2) || 0 !== this.lastTokEnd && !j.test(this.input.slice(this.lastTokEnd, this.pos)) ? this.finishOp(O.incDec, 2) : (this.skipLineComment(3), this.skipSpace(), this.nextToken()) : 61 === t3 ? this.finishOp(O.assign, 2) : this.finishOp(O.plusMin, 1);
        }, je.readToken_lt_gt = function(e3) {
          var t3 = this.input.charCodeAt(this.pos + 1), i2 = 1;
          return t3 === e3 ? (i2 = 62 === e3 && 62 === this.input.charCodeAt(this.pos + 2) ? 3 : 2, 61 === this.input.charCodeAt(this.pos + i2) ? this.finishOp(O.assign, i2 + 1) : this.finishOp(O.bitShift, i2)) : 33 !== t3 || 60 !== e3 || this.inModule || 45 !== this.input.charCodeAt(this.pos + 2) || 45 !== this.input.charCodeAt(this.pos + 3) ? (61 === t3 && (i2 = 2), this.finishOp(O.relational, i2)) : (this.skipLineComment(4), this.skipSpace(), this.nextToken());
        }, je.readToken_eq_excl = function(e3) {
          var t3 = this.input.charCodeAt(this.pos + 1);
          return 61 === t3 ? this.finishOp(O.equality, 61 === this.input.charCodeAt(this.pos + 2) ? 3 : 2) : 61 === e3 && 62 === t3 && this.options.ecmaVersion >= 6 ? (this.pos += 2, this.finishToken(O.arrow)) : this.finishOp(61 === e3 ? O.eq : O.prefix, 1);
        }, je.readToken_question = function() {
          var e3 = this.options.ecmaVersion;
          if (e3 >= 11) {
            var t3 = this.input.charCodeAt(this.pos + 1);
            if (46 === t3) {
              var i2 = this.input.charCodeAt(this.pos + 2);
              if (i2 < 48 || i2 > 57) return this.finishOp(O.questionDot, 2);
            }
            if (63 === t3) {
              if (e3 >= 12) {
                if (61 === this.input.charCodeAt(this.pos + 2)) return this.finishOp(O.assign, 3);
              }
              return this.finishOp(O.coalesce, 2);
            }
          }
          return this.finishOp(O.question, 1);
        }, je.readToken_numberSign = function() {
          var e3 = 35;
          if (this.options.ecmaVersion >= 13 && (++this.pos, isIdentifierStart(e3 = this.fullCharCodeAtPos(), true) || 92 === e3)) return this.finishToken(O.privateId, this.readWord1());
          this.raise(this.pos, "Unexpected character '" + codePointToString(e3) + "'");
        }, je.getTokenFromCode = function(e3) {
          switch (e3) {
            case 46:
              return this.readToken_dot();
            case 40:
              return ++this.pos, this.finishToken(O.parenL);
            case 41:
              return ++this.pos, this.finishToken(O.parenR);
            case 59:
              return ++this.pos, this.finishToken(O.semi);
            case 44:
              return ++this.pos, this.finishToken(O.comma);
            case 91:
              return ++this.pos, this.finishToken(O.bracketL);
            case 93:
              return ++this.pos, this.finishToken(O.bracketR);
            case 123:
              return ++this.pos, this.finishToken(O.braceL);
            case 125:
              return ++this.pos, this.finishToken(O.braceR);
            case 58:
              return ++this.pos, this.finishToken(O.colon);
            case 96:
              if (this.options.ecmaVersion < 6) break;
              return ++this.pos, this.finishToken(O.backQuote);
            case 48:
              var t3 = this.input.charCodeAt(this.pos + 1);
              if (120 === t3 || 88 === t3) return this.readRadixNumber(16);
              if (this.options.ecmaVersion >= 6) {
                if (111 === t3 || 79 === t3) return this.readRadixNumber(8);
                if (98 === t3 || 66 === t3) return this.readRadixNumber(2);
              }
            case 49:
            case 50:
            case 51:
            case 52:
            case 53:
            case 54:
            case 55:
            case 56:
            case 57:
              return this.readNumber(false);
            case 34:
            case 39:
              return this.readString(e3);
            case 47:
              return this.readToken_slash();
            case 37:
            case 42:
              return this.readToken_mult_modulo_exp(e3);
            case 124:
            case 38:
              return this.readToken_pipe_amp(e3);
            case 94:
              return this.readToken_caret();
            case 43:
            case 45:
              return this.readToken_plus_min(e3);
            case 60:
            case 62:
              return this.readToken_lt_gt(e3);
            case 61:
            case 33:
              return this.readToken_eq_excl(e3);
            case 63:
              return this.readToken_question();
            case 126:
              return this.finishOp(O.prefix, 1);
            case 35:
              return this.readToken_numberSign();
          }
          this.raise(this.pos, "Unexpected character '" + codePointToString(e3) + "'");
        }, je.finishOp = function(e3, t3) {
          var i2 = this.input.slice(this.pos, this.pos + t3);
          return this.pos += t3, this.finishToken(e3, i2);
        }, je.readRegexp = function() {
          for (var e3, t3, i2 = this.pos; ; ) {
            this.pos >= this.input.length && this.raise(i2, "Unterminated regular expression");
            var n2 = this.input.charAt(this.pos);
            if (j.test(n2) && this.raise(i2, "Unterminated regular expression"), e3) e3 = false;
            else {
              if ("[" === n2) t3 = true;
              else if ("]" === n2 && t3) t3 = false;
              else if ("/" === n2 && !t3) break;
              e3 = "\\" === n2;
            }
            ++this.pos;
          }
          var a2 = this.input.slice(i2, this.pos);
          ++this.pos;
          var c2 = this.pos, l2 = this.readWord1();
          this.containsEsc && this.unexpected(c2);
          var y2 = this.regexpState || (this.regexpState = new acorn_RegExpValidationState(this));
          y2.reset(i2, a2, l2), this.validateRegExpFlags(y2), this.validateRegExpPattern(y2);
          var E2 = null;
          try {
            E2 = new RegExp(a2, l2);
          } catch (e4) {
          }
          return this.finishToken(O.regexp, { pattern: a2, flags: l2, value: E2 });
        }, je.readInt = function(e3, t3, i2) {
          for (var n2 = this.options.ecmaVersion >= 12 && void 0 === t3, a2 = i2 && 48 === this.input.charCodeAt(this.pos), c2 = this.pos, l2 = 0, y2 = 0, E2 = 0, w2 = null == t3 ? 1 / 0 : t3; E2 < w2; ++E2, ++this.pos) {
            var C2 = this.input.charCodeAt(this.pos), S2 = void 0;
            if (n2 && 95 === C2) a2 && this.raiseRecoverable(this.pos, "Numeric separator is not allowed in legacy octal numeric literals"), 95 === y2 && this.raiseRecoverable(this.pos, "Numeric separator must be exactly one underscore"), 0 === E2 && this.raiseRecoverable(this.pos, "Numeric separator is not allowed at the first of digits"), y2 = C2;
            else {
              if ((S2 = C2 >= 97 ? C2 - 97 + 10 : C2 >= 65 ? C2 - 65 + 10 : C2 >= 48 && C2 <= 57 ? C2 - 48 : 1 / 0) >= e3) break;
              y2 = C2, l2 = l2 * e3 + S2;
            }
          }
          return n2 && 95 === y2 && this.raiseRecoverable(this.pos - 1, "Numeric separator is not allowed at the last of digits"), this.pos === c2 || null != t3 && this.pos - c2 !== t3 ? null : l2;
        }, je.readRadixNumber = function(e3) {
          var t3 = this.pos;
          this.pos += 2;
          var i2 = this.readInt(e3);
          return null == i2 && this.raise(this.start + 2, "Expected number in radix " + e3), this.options.ecmaVersion >= 11 && 110 === this.input.charCodeAt(this.pos) ? (i2 = stringToBigInt(this.input.slice(t3, this.pos)), ++this.pos) : isIdentifierStart(this.fullCharCodeAtPos()) && this.raise(this.pos, "Identifier directly after number"), this.finishToken(O.num, i2);
        }, je.readNumber = function(e3) {
          var t3 = this.pos;
          e3 || null !== this.readInt(10, void 0, true) || this.raise(t3, "Invalid number");
          var i2 = this.pos - t3 >= 2 && 48 === this.input.charCodeAt(t3);
          i2 && this.strict && this.raise(t3, "Invalid number");
          var n2 = this.input.charCodeAt(this.pos);
          if (!i2 && !e3 && this.options.ecmaVersion >= 11 && 110 === n2) {
            var a2 = stringToBigInt(this.input.slice(t3, this.pos));
            return ++this.pos, isIdentifierStart(this.fullCharCodeAtPos()) && this.raise(this.pos, "Identifier directly after number"), this.finishToken(O.num, a2);
          }
          i2 && /[89]/.test(this.input.slice(t3, this.pos)) && (i2 = false), 46 !== n2 || i2 || (++this.pos, this.readInt(10), n2 = this.input.charCodeAt(this.pos)), 69 !== n2 && 101 !== n2 || i2 || (43 !== (n2 = this.input.charCodeAt(++this.pos)) && 45 !== n2 || ++this.pos, null === this.readInt(10) && this.raise(t3, "Invalid number")), isIdentifierStart(this.fullCharCodeAtPos()) && this.raise(this.pos, "Identifier directly after number");
          var c2, l2 = (c2 = this.input.slice(t3, this.pos), i2 ? parseInt(c2, 8) : parseFloat(c2.replace(/_/g, "")));
          return this.finishToken(O.num, l2);
        }, je.readCodePoint = function() {
          var e3;
          if (123 === this.input.charCodeAt(this.pos)) {
            this.options.ecmaVersion < 6 && this.unexpected();
            var t3 = ++this.pos;
            e3 = this.readHexChar(this.input.indexOf("}", this.pos) - this.pos), ++this.pos, e3 > 1114111 && this.invalidStringToken(t3, "Code point out of bounds");
          } else e3 = this.readHexChar(4);
          return e3;
        }, je.readString = function(e3) {
          for (var t3 = "", i2 = ++this.pos; ; ) {
            this.pos >= this.input.length && this.raise(this.start, "Unterminated string constant");
            var n2 = this.input.charCodeAt(this.pos);
            if (n2 === e3) break;
            92 === n2 ? (t3 += this.input.slice(i2, this.pos), t3 += this.readEscapedChar(false), i2 = this.pos) : 8232 === n2 || 8233 === n2 ? (this.options.ecmaVersion < 10 && this.raise(this.start, "Unterminated string constant"), ++this.pos, this.options.locations && (this.curLine++, this.lineStart = this.pos)) : (isNewLine(n2) && this.raise(this.start, "Unterminated string constant"), ++this.pos);
          }
          return t3 += this.input.slice(i2, this.pos++), this.finishToken(O.string, t3);
        };
        var Fe = {};
        je.tryReadTemplateToken = function() {
          this.inTemplateElement = true;
          try {
            this.readTmplToken();
          } catch (e3) {
            if (e3 !== Fe) throw e3;
            this.readInvalidTemplateToken();
          }
          this.inTemplateElement = false;
        }, je.invalidStringToken = function(e3, t3) {
          if (this.inTemplateElement && this.options.ecmaVersion >= 9) throw Fe;
          this.raise(e3, t3);
        }, je.readTmplToken = function() {
          for (var e3 = "", t3 = this.pos; ; ) {
            this.pos >= this.input.length && this.raise(this.start, "Unterminated template");
            var i2 = this.input.charCodeAt(this.pos);
            if (96 === i2 || 36 === i2 && 123 === this.input.charCodeAt(this.pos + 1)) return this.pos !== this.start || this.type !== O.template && this.type !== O.invalidTemplate ? (e3 += this.input.slice(t3, this.pos), this.finishToken(O.template, e3)) : 36 === i2 ? (this.pos += 2, this.finishToken(O.dollarBraceL)) : (++this.pos, this.finishToken(O.backQuote));
            if (92 === i2) e3 += this.input.slice(t3, this.pos), e3 += this.readEscapedChar(true), t3 = this.pos;
            else if (isNewLine(i2)) {
              switch (e3 += this.input.slice(t3, this.pos), ++this.pos, i2) {
                case 13:
                  10 === this.input.charCodeAt(this.pos) && ++this.pos;
                case 10:
                  e3 += "\n";
                  break;
                default:
                  e3 += String.fromCharCode(i2);
              }
              this.options.locations && (++this.curLine, this.lineStart = this.pos), t3 = this.pos;
            } else ++this.pos;
          }
        }, je.readInvalidTemplateToken = function() {
          for (; this.pos < this.input.length; this.pos++) switch (this.input[this.pos]) {
            case "\\":
              ++this.pos;
              break;
            case "$":
              if ("{" !== this.input[this.pos + 1]) break;
            case "`":
              return this.finishToken(O.invalidTemplate, this.input.slice(this.start, this.pos));
            case "\r":
              "\n" === this.input[this.pos + 1] && ++this.pos;
            case "\n":
            case "\u2028":
            case "\u2029":
              ++this.curLine, this.lineStart = this.pos + 1;
          }
          this.raise(this.start, "Unterminated template");
        }, je.readEscapedChar = function(e3) {
          var t3 = this.input.charCodeAt(++this.pos);
          switch (++this.pos, t3) {
            case 110:
              return "\n";
            case 114:
              return "\r";
            case 120:
              return String.fromCharCode(this.readHexChar(2));
            case 117:
              return codePointToString(this.readCodePoint());
            case 116:
              return "	";
            case 98:
              return "\b";
            case 118:
              return "\v";
            case 102:
              return "\f";
            case 13:
              10 === this.input.charCodeAt(this.pos) && ++this.pos;
            case 10:
              return this.options.locations && (this.lineStart = this.pos, ++this.curLine), "";
            case 56:
            case 57:
              if (this.strict && this.invalidStringToken(this.pos - 1, "Invalid escape sequence"), e3) {
                var i2 = this.pos - 1;
                this.invalidStringToken(i2, "Invalid escape sequence in template string");
              }
            default:
              if (t3 >= 48 && t3 <= 55) {
                var n2 = this.input.substr(this.pos - 1, 3).match(/^[0-7]+/)[0], a2 = parseInt(n2, 8);
                return a2 > 255 && (n2 = n2.slice(0, -1), a2 = parseInt(n2, 8)), this.pos += n2.length - 1, t3 = this.input.charCodeAt(this.pos), "0" === n2 && 56 !== t3 && 57 !== t3 || !this.strict && !e3 || this.invalidStringToken(this.pos - 1 - n2.length, e3 ? "Octal literal in template string" : "Octal literal in strict mode"), String.fromCharCode(a2);
              }
              return isNewLine(t3) ? (this.options.locations && (this.lineStart = this.pos, ++this.curLine), "") : String.fromCharCode(t3);
          }
        }, je.readHexChar = function(e3) {
          var t3 = this.pos, i2 = this.readInt(16, e3);
          return null === i2 && this.invalidStringToken(t3, "Bad character escape sequence"), i2;
        }, je.readWord1 = function() {
          this.containsEsc = false;
          for (var e3 = "", t3 = true, i2 = this.pos, n2 = this.options.ecmaVersion >= 6; this.pos < this.input.length; ) {
            var a2 = this.fullCharCodeAtPos();
            if (isIdentifierChar(a2, n2)) this.pos += a2 <= 65535 ? 1 : 2;
            else {
              if (92 !== a2) break;
              this.containsEsc = true, e3 += this.input.slice(i2, this.pos);
              var c2 = this.pos;
              117 !== this.input.charCodeAt(++this.pos) && this.invalidStringToken(this.pos, "Expecting Unicode escape sequence \\uXXXX"), ++this.pos;
              var l2 = this.readCodePoint();
              (t3 ? isIdentifierStart : isIdentifierChar)(l2, n2) || this.invalidStringToken(c2, "Invalid Unicode escape"), e3 += codePointToString(l2), i2 = this.pos;
            }
            t3 = false;
          }
          return e3 + this.input.slice(i2, this.pos);
        }, je.readWord = function() {
          var e3 = this.readWord1(), t3 = O.name;
          return this.keywords.test(e3) && (t3 = N[e3]), this.finishToken(t3, e3);
        };
        acorn_Parser.acorn = { Parser: acorn_Parser, version: "8.16.0", defaultOptions: X, Position: acorn_Position, SourceLocation: acorn_SourceLocation, getLineInfo, Node: acorn_Node, TokenType: acorn_TokenType, tokTypes: O, keywordTypes: N, TokContext: acorn_TokContext, tokContexts: fe, isIdentifierChar, isIdentifierStart, Token: acorn_Token, isNewLine, lineBreak: j, lineBreakG: F, nonASCIIwhitespace: B };
        var Be = __webpack_require__("node:module"), $e = __webpack_require__("node:fs");
        String.fromCharCode;
        const qe = /\/$|\/\?|\/#/, Ge = /^\.?\//;
        function hasTrailingSlash(e3 = "", t3) {
          return t3 ? qe.test(e3) : e3.endsWith("/");
        }
        function withTrailingSlash(e3 = "", t3) {
          if (!t3) return e3.endsWith("/") ? e3 : e3 + "/";
          if (hasTrailingSlash(e3, true)) return e3 || "/";
          let i2 = e3, n2 = "";
          const a2 = e3.indexOf("#");
          if (-1 !== a2 && (i2 = e3.slice(0, a2), n2 = e3.slice(a2), !i2)) return n2;
          const [c2, ...l2] = i2.split("?");
          return c2 + "/" + (l2.length > 0 ? `?${l2.join("?")}` : "") + n2;
        }
        function isNonEmptyURL(e3) {
          return e3 && "/" !== e3;
        }
        function dist_joinURL(e3, ...t3) {
          let i2 = e3 || "";
          for (const e4 of t3.filter((e5) => isNonEmptyURL(e5))) if (i2) {
            const t4 = e4.replace(Ge, "");
            i2 = withTrailingSlash(i2) + t4;
          } else i2 = e4;
          return i2;
        }
        /* @__PURE__ */ Symbol.for("ufo:protocolRelative");
        const Ke = /^[A-Za-z]:\//;
        function pathe_M_eThtNZ_normalizeWindowsPath(e3 = "") {
          return e3 ? e3.replace(/\\/g, "/").replace(Ke, (e4) => e4.toUpperCase()) : e3;
        }
        const He = /^[/\\]{2}/, ze = /^[/\\](?![/\\])|^[/\\]{2}(?!\.)|^[A-Za-z]:[/\\]/, Je = /^[A-Za-z]:$/, Ye = /.(\.[^./]+|\.)$/, pathe_M_eThtNZ_normalize = function(e3) {
          if (0 === e3.length) return ".";
          const t3 = (e3 = pathe_M_eThtNZ_normalizeWindowsPath(e3)).match(He), i2 = isAbsolute(e3), n2 = "/" === e3[e3.length - 1];
          return 0 === (e3 = normalizeString(e3, !i2)).length ? i2 ? "/" : n2 ? "./" : "." : (n2 && (e3 += "/"), Je.test(e3) && (e3 += "/"), t3 ? i2 ? `//${e3}` : `//./${e3}` : i2 && !isAbsolute(e3) ? `/${e3}` : e3);
        }, pathe_M_eThtNZ_join = function(...e3) {
          let t3 = "";
          for (const i2 of e3) if (i2) if (t3.length > 0) {
            const e4 = "/" === t3[t3.length - 1], n2 = "/" === i2[0];
            t3 += e4 && n2 ? i2.slice(1) : e4 || n2 ? i2 : `/${i2}`;
          } else t3 += i2;
          return pathe_M_eThtNZ_normalize(t3);
        };
        function pathe_M_eThtNZ_cwd() {
          return "undefined" != typeof process && "function" == typeof process.cwd ? process.cwd().replace(/\\/g, "/") : "/";
        }
        const pathe_M_eThtNZ_resolve = function(...e3) {
          let t3 = "", i2 = false;
          for (let n2 = (e3 = e3.map((e4) => pathe_M_eThtNZ_normalizeWindowsPath(e4))).length - 1; n2 >= -1 && !i2; n2--) {
            const a2 = n2 >= 0 ? e3[n2] : pathe_M_eThtNZ_cwd();
            a2 && 0 !== a2.length && (t3 = `${a2}/${t3}`, i2 = isAbsolute(a2));
          }
          return t3 = normalizeString(t3, !i2), i2 && !isAbsolute(t3) ? `/${t3}` : t3.length > 0 ? t3 : ".";
        };
        function normalizeString(e3, t3) {
          let i2 = "", n2 = 0, a2 = -1, c2 = 0, l2 = null;
          for (let y2 = 0; y2 <= e3.length; ++y2) {
            if (y2 < e3.length) l2 = e3[y2];
            else {
              if ("/" === l2) break;
              l2 = "/";
            }
            if ("/" === l2) {
              if (a2 === y2 - 1 || 1 === c2) ;
              else if (2 === c2) {
                if (i2.length < 2 || 2 !== n2 || "." !== i2[i2.length - 1] || "." !== i2[i2.length - 2]) {
                  if (i2.length > 2) {
                    const e4 = i2.lastIndexOf("/");
                    -1 === e4 ? (i2 = "", n2 = 0) : (i2 = i2.slice(0, e4), n2 = i2.length - 1 - i2.lastIndexOf("/")), a2 = y2, c2 = 0;
                    continue;
                  }
                  if (i2.length > 0) {
                    i2 = "", n2 = 0, a2 = y2, c2 = 0;
                    continue;
                  }
                }
                t3 && (i2 += i2.length > 0 ? "/.." : "..", n2 = 2);
              } else i2.length > 0 ? i2 += `/${e3.slice(a2 + 1, y2)}` : i2 = e3.slice(a2 + 1, y2), n2 = y2 - a2 - 1;
              a2 = y2, c2 = 0;
            } else "." === l2 && -1 !== c2 ? ++c2 : c2 = -1;
          }
          return i2;
        }
        const isAbsolute = function(e3) {
          return ze.test(e3);
        }, extname2 = function(e3) {
          if (".." === e3) return "";
          const t3 = Ye.exec(pathe_M_eThtNZ_normalizeWindowsPath(e3));
          return t3 && t3[1] || "";
        }, pathe_M_eThtNZ_dirname = function(e3) {
          const t3 = pathe_M_eThtNZ_normalizeWindowsPath(e3).replace(/\/$/, "").split("/").slice(0, -1);
          return 1 === t3.length && Je.test(t3[0]) && (t3[0] += "/"), t3.join("/") || (isAbsolute(e3) ? "/" : ".");
        }, basename = function(e3, t3) {
          const i2 = pathe_M_eThtNZ_normalizeWindowsPath(e3).split("/");
          let n2 = "";
          for (let e4 = i2.length - 1; e4 >= 0; e4--) {
            const t4 = i2[e4];
            if (t4) {
              n2 = t4;
              break;
            }
          }
          return t3 && n2.endsWith(t3) ? n2.slice(0, -t3.length) : n2;
        }, Qe = require("url"), Ze = require("assert"), Xe = require("process");
        var et = __webpack_require__("node:path");
        const tt = require("v8"), it = require("util"), st = new Set(Be.builtinModules);
        function normalizeSlash(e3) {
          return e3.replace(/\\/g, "/");
        }
        const rt = {}.hasOwnProperty, nt = /^([A-Z][a-z\d]*)+$/, at = /* @__PURE__ */ new Set(["string", "function", "number", "object", "Function", "Object", "boolean", "bigint", "symbol"]), ot = {};
        function formatList(e3, t3 = "and") {
          return e3.length < 3 ? e3.join(` ${t3} `) : `${e3.slice(0, -1).join(", ")}, ${t3} ${e3[e3.length - 1]}`;
        }
        const ct = /* @__PURE__ */ new Map();
        let ht;
        function createError(e3, t3, i2) {
          return ct.set(e3, t3), /* @__PURE__ */ (function(e4, t4) {
            return NodeError;
            function NodeError(...i3) {
              const n2 = Error.stackTraceLimit;
              isErrorStackTraceLimitWritable() && (Error.stackTraceLimit = 0);
              const a2 = new e4();
              isErrorStackTraceLimitWritable() && (Error.stackTraceLimit = n2);
              const c2 = (function(e5, t5, i4) {
                const n3 = ct.get(e5);
                if (Ze.ok(void 0 !== n3, "expected `message` to be found"), "function" == typeof n3) return Ze.ok(n3.length <= t5.length, `Code: ${e5}; The provided arguments length (${t5.length}) does not match the required ones (${n3.length}).`), Reflect.apply(n3, i4, t5);
                const a3 = /%[dfijoOs]/g;
                let c3 = 0;
                for (; null !== a3.exec(n3); ) c3++;
                return Ze.ok(c3 === t5.length, `Code: ${e5}; The provided arguments length (${t5.length}) does not match the required ones (${c3}).`), 0 === t5.length ? n3 : (t5.unshift(n3), Reflect.apply(it.format, null, t5));
              })(t4, i3, a2);
              return Object.defineProperties(a2, { message: { value: c2, enumerable: false, writable: true, configurable: true }, toString: { value() {
                return `${this.name} [${t4}]: ${this.message}`;
              }, enumerable: false, writable: true, configurable: true } }), lt(a2), a2.code = t4, a2;
            }
          })(i2, e3);
        }
        function isErrorStackTraceLimitWritable() {
          try {
            if (tt.startupSnapshot.isBuildingSnapshot()) return false;
          } catch {
          }
          const e3 = Object.getOwnPropertyDescriptor(Error, "stackTraceLimit");
          return void 0 === e3 ? Object.isExtensible(Error) : rt.call(e3, "writable") && void 0 !== e3.writable ? e3.writable : void 0 !== e3.set;
        }
        ot.ERR_INVALID_ARG_TYPE = createError("ERR_INVALID_ARG_TYPE", (e3, t3, i2) => {
          Ze.ok("string" == typeof e3, "'name' must be a string"), Array.isArray(t3) || (t3 = [t3]);
          let n2 = "The ";
          if (e3.endsWith(" argument")) n2 += `${e3} `;
          else {
            const t4 = e3.includes(".") ? "property" : "argument";
            n2 += `"${e3}" ${t4} `;
          }
          n2 += "must be ";
          const a2 = [], c2 = [], l2 = [];
          for (const e4 of t3) Ze.ok("string" == typeof e4, "All expected entries have to be of type string"), at.has(e4) ? a2.push(e4.toLowerCase()) : null === nt.exec(e4) ? (Ze.ok("object" !== e4, 'The value "object" should be written as "Object"'), l2.push(e4)) : c2.push(e4);
          if (c2.length > 0) {
            const e4 = a2.indexOf("object");
            -1 !== e4 && (a2.slice(e4, 1), c2.push("Object"));
          }
          return a2.length > 0 && (n2 += `${a2.length > 1 ? "one of type" : "of type"} ${formatList(a2, "or")}`, (c2.length > 0 || l2.length > 0) && (n2 += " or ")), c2.length > 0 && (n2 += `an instance of ${formatList(c2, "or")}`, l2.length > 0 && (n2 += " or ")), l2.length > 0 && (l2.length > 1 ? n2 += `one of ${formatList(l2, "or")}` : (l2[0].toLowerCase() !== l2[0] && (n2 += "an "), n2 += `${l2[0]}`)), n2 += `. Received ${(function(e4) {
            if (null == e4) return String(e4);
            if ("function" == typeof e4 && e4.name) return `function ${e4.name}`;
            if ("object" == typeof e4) return e4.constructor && e4.constructor.name ? `an instance of ${e4.constructor.name}` : `${(0, it.inspect)(e4, { depth: -1 })}`;
            let t4 = (0, it.inspect)(e4, { colors: false });
            t4.length > 28 && (t4 = `${t4.slice(0, 25)}...`);
            return `type ${typeof e4} (${t4})`;
          })(i2)}`, n2;
        }, TypeError), ot.ERR_INVALID_MODULE_SPECIFIER = createError("ERR_INVALID_MODULE_SPECIFIER", (e3, t3, i2 = void 0) => `Invalid module "${e3}" ${t3}${i2 ? ` imported from ${i2}` : ""}`, TypeError), ot.ERR_INVALID_PACKAGE_CONFIG = createError("ERR_INVALID_PACKAGE_CONFIG", (e3, t3, i2) => `Invalid package config ${e3}${t3 ? ` while importing ${t3}` : ""}${i2 ? `. ${i2}` : ""}`, Error), ot.ERR_INVALID_PACKAGE_TARGET = createError("ERR_INVALID_PACKAGE_TARGET", (e3, t3, i2, n2 = false, a2 = void 0) => {
          const c2 = "string" == typeof i2 && !n2 && i2.length > 0 && !i2.startsWith("./");
          return "." === t3 ? (Ze.ok(false === n2), `Invalid "exports" main target ${JSON.stringify(i2)} defined in the package config ${e3}package.json${a2 ? ` imported from ${a2}` : ""}${c2 ? '; targets must start with "./"' : ""}`) : `Invalid "${n2 ? "imports" : "exports"}" target ${JSON.stringify(i2)} defined for '${t3}' in the package config ${e3}package.json${a2 ? ` imported from ${a2}` : ""}${c2 ? '; targets must start with "./"' : ""}`;
        }, Error), ot.ERR_MODULE_NOT_FOUND = createError("ERR_MODULE_NOT_FOUND", (e3, t3, i2 = false) => `Cannot find ${i2 ? "module" : "package"} '${e3}' imported from ${t3}`, Error), ot.ERR_NETWORK_IMPORT_DISALLOWED = createError("ERR_NETWORK_IMPORT_DISALLOWED", "import of '%s' by %s is not supported: %s", Error), ot.ERR_PACKAGE_IMPORT_NOT_DEFINED = createError("ERR_PACKAGE_IMPORT_NOT_DEFINED", (e3, t3, i2) => `Package import specifier "${e3}" is not defined${t3 ? ` in package ${t3}package.json` : ""} imported from ${i2}`, TypeError), ot.ERR_PACKAGE_PATH_NOT_EXPORTED = createError("ERR_PACKAGE_PATH_NOT_EXPORTED", (e3, t3, i2 = void 0) => "." === t3 ? `No "exports" main defined in ${e3}package.json${i2 ? ` imported from ${i2}` : ""}` : `Package subpath '${t3}' is not defined by "exports" in ${e3}package.json${i2 ? ` imported from ${i2}` : ""}`, Error), ot.ERR_UNSUPPORTED_DIR_IMPORT = createError("ERR_UNSUPPORTED_DIR_IMPORT", "Directory import '%s' is not supported resolving ES modules imported from %s", Error), ot.ERR_UNSUPPORTED_RESOLVE_REQUEST = createError("ERR_UNSUPPORTED_RESOLVE_REQUEST", 'Failed to resolve module specifier "%s" from "%s": Invalid relative URL or base scheme is not hierarchical.', TypeError), ot.ERR_UNKNOWN_FILE_EXTENSION = createError("ERR_UNKNOWN_FILE_EXTENSION", (e3, t3) => `Unknown file extension "${e3}" for ${t3}`, TypeError), ot.ERR_INVALID_ARG_VALUE = createError("ERR_INVALID_ARG_VALUE", (e3, t3, i2 = "is invalid") => {
          let n2 = (0, it.inspect)(t3);
          n2.length > 128 && (n2 = `${n2.slice(0, 128)}...`);
          return `The ${e3.includes(".") ? "property" : "argument"} '${e3}' ${i2}. Received ${n2}`;
        }, TypeError);
        const lt = (function(e3) {
          const t3 = "__node_internal_" + e3.name;
          return Object.defineProperty(e3, "name", { value: t3 }), e3;
        })(function(e3) {
          const t3 = isErrorStackTraceLimitWritable();
          return t3 && (ht = Error.stackTraceLimit, Error.stackTraceLimit = Number.POSITIVE_INFINITY), Error.captureStackTrace(e3), t3 && (Error.stackTraceLimit = ht), e3;
        });
        const pt = {}.hasOwnProperty, { ERR_INVALID_PACKAGE_CONFIG: ut } = ot, dt = /* @__PURE__ */ new Map();
        function read(e3, { base: t3, specifier: i2 }) {
          const n2 = dt.get(e3);
          if (n2) return n2;
          let a2;
          try {
            a2 = $e.readFileSync(et.toNamespacedPath(e3), "utf8");
          } catch (e4) {
            const t4 = e4;
            if ("ENOENT" !== t4.code) throw t4;
          }
          const c2 = { exists: false, pjsonPath: e3, main: void 0, name: void 0, type: "none", exports: void 0, imports: void 0 };
          if (void 0 !== a2) {
            let n3;
            try {
              n3 = JSON.parse(a2);
            } catch (n4) {
              const a3 = n4, c3 = new ut(e3, (t3 ? `"${i2}" from ` : "") + (0, Qe.fileURLToPath)(t3 || i2), a3.message);
              throw c3.cause = a3, c3;
            }
            c2.exists = true, pt.call(n3, "name") && "string" == typeof n3.name && (c2.name = n3.name), pt.call(n3, "main") && "string" == typeof n3.main && (c2.main = n3.main), pt.call(n3, "exports") && (c2.exports = n3.exports), pt.call(n3, "imports") && (c2.imports = n3.imports), !pt.call(n3, "type") || "commonjs" !== n3.type && "module" !== n3.type || (c2.type = n3.type);
          }
          return dt.set(e3, c2), c2;
        }
        function getPackageScopeConfig(e3) {
          let t3 = new URL("package.json", e3);
          for (; ; ) {
            if (t3.pathname.endsWith("node_modules/package.json")) break;
            const i2 = read((0, Qe.fileURLToPath)(t3), { specifier: e3 });
            if (i2.exists) return i2;
            const n2 = t3;
            if (t3 = new URL("../package.json", t3), t3.pathname === n2.pathname) break;
          }
          return { pjsonPath: (0, Qe.fileURLToPath)(t3), exists: false, type: "none" };
        }
        function getPackageType(e3) {
          return getPackageScopeConfig(e3).type;
        }
        const { ERR_UNKNOWN_FILE_EXTENSION: ft } = ot, mt = {}.hasOwnProperty, gt = { __proto__: null, ".cjs": "commonjs", ".js": "module", ".json": "json", ".mjs": "module" };
        const xt = { __proto__: null, "data:": function(e3) {
          const { 1: t3 } = /^([^/]+\/[^;,]+)[^,]*?(;base64)?,/.exec(e3.pathname) || [null, null, null];
          return (function(e4) {
            return e4 && /\s*(text|application)\/javascript\s*(;\s*charset=utf-?8\s*)?/i.test(e4) ? "module" : "application/json" === e4 ? "json" : null;
          })(t3);
        }, "file:": function(e3, t3, i2) {
          const n2 = (function(e4) {
            const t4 = e4.pathname;
            let i3 = t4.length;
            for (; i3--; ) {
              const e5 = t4.codePointAt(i3);
              if (47 === e5) return "";
              if (46 === e5) return 47 === t4.codePointAt(i3 - 1) ? "" : t4.slice(i3);
            }
            return "";
          })(e3);
          if (".js" === n2) {
            const t4 = getPackageType(e3);
            return "none" !== t4 ? t4 : "commonjs";
          }
          if ("" === n2) {
            const t4 = getPackageType(e3);
            return "none" === t4 || "commonjs" === t4 ? "commonjs" : "module";
          }
          const a2 = gt[n2];
          if (a2) return a2;
          if (i2) return;
          const c2 = (0, Qe.fileURLToPath)(e3);
          throw new ft(n2, c2);
        }, "http:": getHttpProtocolModuleFormat, "https:": getHttpProtocolModuleFormat, "node:": () => "builtin" };
        function getHttpProtocolModuleFormat() {
        }
        const vt = Object.freeze(["node", "import"]), yt = new Set(vt);
        function getConditionsSet(e3) {
          return yt;
        }
        const _t = RegExp.prototype[Symbol.replace], { ERR_INVALID_MODULE_SPECIFIER: Et, ERR_INVALID_PACKAGE_CONFIG: bt, ERR_INVALID_PACKAGE_TARGET: kt, ERR_MODULE_NOT_FOUND: wt, ERR_PACKAGE_IMPORT_NOT_DEFINED: Ct, ERR_PACKAGE_PATH_NOT_EXPORTED: St, ERR_UNSUPPORTED_DIR_IMPORT: It, ERR_UNSUPPORTED_RESOLVE_REQUEST: Tt } = ot, Rt = {}.hasOwnProperty, At = /(^|\\|\/)((\.|%2e)(\.|%2e)?|(n|%6e|%4e)(o|%6f|%4f)(d|%64|%44)(e|%65|%45)(_|%5f)(m|%6d|%4d)(o|%6f|%4f)(d|%64|%44)(u|%75|%55)(l|%6c|%4c)(e|%65|%45)(s|%73|%53))?(\\|\/|$)/i, Pt = /(^|\\|\/)((\.|%2e)(\.|%2e)?|(n|%6e|%4e)(o|%6f|%4f)(d|%64|%44)(e|%65|%45)(_|%5f)(m|%6d|%4d)(o|%6f|%4f)(d|%64|%44)(u|%75|%55)(l|%6c|%4c)(e|%65|%45)(s|%73|%53))(\\|\/|$)/i, Lt = /^\.|%|\\/, Nt = /\*/g, Ot = /%2f|%5c/i, Dt = /* @__PURE__ */ new Set(), Vt = /[/\\]{2}/;
        function emitInvalidSegmentDeprecation(e3, t3, i2, n2, a2, c2, l2) {
          if (Xe.noDeprecation) return;
          const y2 = (0, Qe.fileURLToPath)(n2), E2 = null !== Vt.exec(l2 ? e3 : t3);
          Xe.emitWarning(`Use of deprecated ${E2 ? "double slash" : "leading or trailing slash matching"} resolving "${e3}" for module request "${t3}" ${t3 === i2 ? "" : `matched to "${i2}" `}in the "${a2 ? "imports" : "exports"}" field module resolution of the package at ${y2}${c2 ? ` imported from ${(0, Qe.fileURLToPath)(c2)}` : ""}.`, "DeprecationWarning", "DEP0166");
        }
        function emitLegacyIndexDeprecation(e3, t3, i2, n2) {
          if (Xe.noDeprecation) return;
          const a2 = (function(e4, t4) {
            const i3 = e4.protocol;
            return mt.call(xt, i3) && xt[i3](e4, t4, true) || null;
          })(e3, { parentURL: i2.href });
          if ("module" !== a2) return;
          const c2 = (0, Qe.fileURLToPath)(e3.href), l2 = (0, Qe.fileURLToPath)(new URL(".", t3)), y2 = (0, Qe.fileURLToPath)(i2);
          n2 ? et.resolve(l2, n2) !== c2 && Xe.emitWarning(`Package ${l2} has a "main" field set to "${n2}", excluding the full filename and extension to the resolved file at "${c2.slice(l2.length)}", imported from ${y2}.
 Automatic extension resolution of the "main" field is deprecated for ES modules.`, "DeprecationWarning", "DEP0151") : Xe.emitWarning(`No "main" or "exports" field defined in the package.json for ${l2} resolving the main entry point "${c2.slice(l2.length)}", imported from ${y2}.
Default "index" lookups for the main are deprecated for ES modules.`, "DeprecationWarning", "DEP0151");
        }
        function tryStatSync(e3) {
          try {
            return (0, $e.statSync)(e3);
          } catch {
          }
        }
        function fileExists(e3) {
          const t3 = (0, $e.statSync)(e3, { throwIfNoEntry: false }), i2 = t3 ? t3.isFile() : void 0;
          return null != i2 && i2;
        }
        function legacyMainResolve(e3, t3, i2) {
          let n2;
          if (void 0 !== t3.main) {
            if (n2 = new URL(t3.main, e3), fileExists(n2)) return n2;
            const a3 = [`./${t3.main}.js`, `./${t3.main}.json`, `./${t3.main}.node`, `./${t3.main}/index.js`, `./${t3.main}/index.json`, `./${t3.main}/index.node`];
            let c3 = -1;
            for (; ++c3 < a3.length && (n2 = new URL(a3[c3], e3), !fileExists(n2)); ) n2 = void 0;
            if (n2) return emitLegacyIndexDeprecation(n2, e3, i2, t3.main), n2;
          }
          const a2 = ["./index.js", "./index.json", "./index.node"];
          let c2 = -1;
          for (; ++c2 < a2.length && (n2 = new URL(a2[c2], e3), !fileExists(n2)); ) n2 = void 0;
          if (n2) return emitLegacyIndexDeprecation(n2, e3, i2, t3.main), n2;
          throw new wt((0, Qe.fileURLToPath)(new URL(".", e3)), (0, Qe.fileURLToPath)(i2));
        }
        function exportsNotFound(e3, t3, i2) {
          return new St((0, Qe.fileURLToPath)(new URL(".", t3)), e3, i2 && (0, Qe.fileURLToPath)(i2));
        }
        function invalidPackageTarget(e3, t3, i2, n2, a2) {
          return t3 = "object" == typeof t3 && null !== t3 ? JSON.stringify(t3, null, "") : `${t3}`, new kt((0, Qe.fileURLToPath)(new URL(".", i2)), e3, t3, n2, a2 && (0, Qe.fileURLToPath)(a2));
        }
        function resolvePackageTargetString(e3, t3, i2, n2, a2, c2, l2, y2, E2) {
          if ("" !== t3 && !c2 && "/" !== e3[e3.length - 1]) throw invalidPackageTarget(i2, e3, n2, l2, a2);
          if (!e3.startsWith("./")) {
            if (l2 && !e3.startsWith("../") && !e3.startsWith("/")) {
              let i3 = false;
              try {
                new URL(e3), i3 = true;
              } catch {
              }
              if (!i3) {
                return packageResolve(c2 ? _t.call(Nt, e3, () => t3) : e3 + t3, n2, E2);
              }
            }
            throw invalidPackageTarget(i2, e3, n2, l2, a2);
          }
          if (null !== At.exec(e3.slice(2))) {
            if (null !== Pt.exec(e3.slice(2))) throw invalidPackageTarget(i2, e3, n2, l2, a2);
            if (!y2) {
              const y3 = c2 ? i2.replace("*", () => t3) : i2 + t3;
              emitInvalidSegmentDeprecation(c2 ? _t.call(Nt, e3, () => t3) : e3, y3, i2, n2, l2, a2, true);
            }
          }
          const w2 = new URL(e3, n2), C2 = w2.pathname, S2 = new URL(".", n2).pathname;
          if (!C2.startsWith(S2)) throw invalidPackageTarget(i2, e3, n2, l2, a2);
          if ("" === t3) return w2;
          if (null !== At.exec(t3)) {
            const E3 = c2 ? i2.replace("*", () => t3) : i2 + t3;
            if (null === Pt.exec(t3)) {
              if (!y2) {
                emitInvalidSegmentDeprecation(c2 ? _t.call(Nt, e3, () => t3) : e3, E3, i2, n2, l2, a2, false);
              }
            } else !(function(e4, t4, i3, n3, a3) {
              const c3 = `request is not a valid match in pattern "${t4}" for the "${n3 ? "imports" : "exports"}" resolution of ${(0, Qe.fileURLToPath)(i3)}`;
              throw new Et(e4, c3, a3 && (0, Qe.fileURLToPath)(a3));
            })(E3, i2, n2, l2, a2);
          }
          return c2 ? new URL(_t.call(Nt, w2.href, () => t3)) : new URL(t3, w2);
        }
        function isArrayIndex(e3) {
          const t3 = Number(e3);
          return `${t3}` === e3 && (t3 >= 0 && t3 < 4294967295);
        }
        function resolvePackageTarget(e3, t3, i2, n2, a2, c2, l2, y2, E2) {
          if ("string" == typeof t3) return resolvePackageTargetString(t3, i2, n2, e3, a2, c2, l2, y2, E2);
          if (Array.isArray(t3)) {
            const w2 = t3;
            if (0 === w2.length) return null;
            let C2, S2 = -1;
            for (; ++S2 < w2.length; ) {
              const t4 = w2[S2];
              let I2;
              try {
                I2 = resolvePackageTarget(e3, t4, i2, n2, a2, c2, l2, y2, E2);
              } catch (e4) {
                if (C2 = e4, "ERR_INVALID_PACKAGE_TARGET" === e4.code) continue;
                throw e4;
              }
              if (void 0 !== I2) {
                if (null !== I2) return I2;
                C2 = null;
              }
            }
            if (null == C2) return null;
            throw C2;
          }
          if ("object" == typeof t3 && null !== t3) {
            const w2 = Object.getOwnPropertyNames(t3);
            let C2 = -1;
            for (; ++C2 < w2.length; ) {
              if (isArrayIndex(w2[C2])) throw new bt((0, Qe.fileURLToPath)(e3), a2, '"exports" cannot contain numeric property keys.');
            }
            for (C2 = -1; ++C2 < w2.length; ) {
              const S2 = w2[C2];
              if ("default" === S2 || E2 && E2.has(S2)) {
                const w3 = resolvePackageTarget(e3, t3[S2], i2, n2, a2, c2, l2, y2, E2);
                if (void 0 === w3) continue;
                return w3;
              }
            }
            return null;
          }
          if (null === t3) return null;
          throw invalidPackageTarget(n2, t3, e3, l2, a2);
        }
        function emitTrailingSlashPatternDeprecation(e3, t3, i2) {
          if (Xe.noDeprecation) return;
          const n2 = (0, Qe.fileURLToPath)(t3);
          Dt.has(n2 + "|" + e3) || (Dt.add(n2 + "|" + e3), Xe.emitWarning(`Use of deprecated trailing slash pattern mapping "${e3}" in the "exports" field module resolution of the package at ${n2}${i2 ? ` imported from ${(0, Qe.fileURLToPath)(i2)}` : ""}. Mapping specifiers ending in "/" is no longer supported.`, "DeprecationWarning", "DEP0155"));
        }
        function packageExportsResolve(e3, t3, i2, n2, a2) {
          let c2 = i2.exports;
          if ((function(e4, t4, i3) {
            if ("string" == typeof e4 || Array.isArray(e4)) return true;
            if ("object" != typeof e4 || null === e4) return false;
            const n3 = Object.getOwnPropertyNames(e4);
            let a3 = false, c3 = 0, l3 = -1;
            for (; ++l3 < n3.length; ) {
              const e5 = n3[l3], y3 = "" === e5 || "." !== e5[0];
              if (0 === c3++) a3 = y3;
              else if (a3 !== y3) throw new bt((0, Qe.fileURLToPath)(t4), i3, `"exports" cannot contain some keys starting with '.' and some not. The exports object must either be an object of package subpath keys or an object of main entry condition name keys only.`);
            }
            return a3;
          })(c2, e3, n2) && (c2 = { ".": c2 }), Rt.call(c2, t3) && !t3.includes("*") && !t3.endsWith("/")) {
            const i3 = resolvePackageTarget(e3, c2[t3], "", t3, n2, false, false, false, a2);
            if (null == i3) throw exportsNotFound(t3, e3, n2);
            return i3;
          }
          let l2 = "", y2 = "";
          const E2 = Object.getOwnPropertyNames(c2);
          let w2 = -1;
          for (; ++w2 < E2.length; ) {
            const i3 = E2[w2], a3 = i3.indexOf("*");
            if (-1 !== a3 && t3.startsWith(i3.slice(0, a3))) {
              t3.endsWith("/") && emitTrailingSlashPatternDeprecation(t3, e3, n2);
              const c3 = i3.slice(a3 + 1);
              t3.length >= i3.length && t3.endsWith(c3) && 1 === patternKeyCompare(l2, i3) && i3.lastIndexOf("*") === a3 && (l2 = i3, y2 = t3.slice(a3, t3.length - c3.length));
            }
          }
          if (l2) {
            const i3 = resolvePackageTarget(e3, c2[l2], y2, l2, n2, true, false, t3.endsWith("/"), a2);
            if (null == i3) throw exportsNotFound(t3, e3, n2);
            return i3;
          }
          throw exportsNotFound(t3, e3, n2);
        }
        function patternKeyCompare(e3, t3) {
          const i2 = e3.indexOf("*"), n2 = t3.indexOf("*"), a2 = -1 === i2 ? e3.length : i2 + 1, c2 = -1 === n2 ? t3.length : n2 + 1;
          return a2 > c2 ? -1 : c2 > a2 || -1 === i2 ? 1 : -1 === n2 || e3.length > t3.length ? -1 : t3.length > e3.length ? 1 : 0;
        }
        function packageImportsResolve(e3, t3, i2) {
          if ("#" === e3 || e3.startsWith("#/") || e3.endsWith("/")) {
            throw new Et(e3, "is not a valid internal imports specifier name", (0, Qe.fileURLToPath)(t3));
          }
          let n2;
          const a2 = getPackageScopeConfig(t3);
          if (a2.exists) {
            n2 = (0, Qe.pathToFileURL)(a2.pjsonPath);
            const c2 = a2.imports;
            if (c2) if (Rt.call(c2, e3) && !e3.includes("*")) {
              const a3 = resolvePackageTarget(n2, c2[e3], "", e3, t3, false, true, false, i2);
              if (null != a3) return a3;
            } else {
              let a3 = "", l2 = "";
              const y2 = Object.getOwnPropertyNames(c2);
              let E2 = -1;
              for (; ++E2 < y2.length; ) {
                const t4 = y2[E2], i3 = t4.indexOf("*");
                if (-1 !== i3 && e3.startsWith(t4.slice(0, -1))) {
                  const n3 = t4.slice(i3 + 1);
                  e3.length >= t4.length && e3.endsWith(n3) && 1 === patternKeyCompare(a3, t4) && t4.lastIndexOf("*") === i3 && (a3 = t4, l2 = e3.slice(i3, e3.length - n3.length));
                }
              }
              if (a3) {
                const e4 = resolvePackageTarget(n2, c2[a3], l2, a3, t3, true, true, false, i2);
                if (null != e4) return e4;
              }
            }
          }
          throw (function(e4, t4, i3) {
            return new Ct(e4, t4 && (0, Qe.fileURLToPath)(new URL(".", t4)), (0, Qe.fileURLToPath)(i3));
          })(e3, n2, t3);
        }
        function packageResolve(e3, t3, i2) {
          if (Be.builtinModules.includes(e3)) return new URL("node:" + e3);
          const { packageName: n2, packageSubpath: a2, isScoped: c2 } = (function(e4, t4) {
            let i3 = e4.indexOf("/"), n3 = true, a3 = false;
            "@" === e4[0] && (a3 = true, -1 === i3 || 0 === e4.length ? n3 = false : i3 = e4.indexOf("/", i3 + 1));
            const c3 = -1 === i3 ? e4 : e4.slice(0, i3);
            if (null !== Lt.exec(c3) && (n3 = false), !n3) throw new Et(e4, "is not a valid package name", (0, Qe.fileURLToPath)(t4));
            return { packageName: c3, packageSubpath: "." + (-1 === i3 ? "" : e4.slice(i3)), isScoped: a3 };
          })(e3, t3), l2 = getPackageScopeConfig(t3);
          if (l2.exists) {
            const e4 = (0, Qe.pathToFileURL)(l2.pjsonPath);
            if (l2.name === n2 && void 0 !== l2.exports && null !== l2.exports) return packageExportsResolve(e4, a2, l2, t3, i2);
          }
          let y2, E2 = new URL("./node_modules/" + n2 + "/package.json", t3), w2 = (0, Qe.fileURLToPath)(E2);
          do {
            const l3 = tryStatSync(w2.slice(0, -13));
            if (!l3 || !l3.isDirectory()) {
              y2 = w2, E2 = new URL((c2 ? "../../../../node_modules/" : "../../../node_modules/") + n2 + "/package.json", E2), w2 = (0, Qe.fileURLToPath)(E2);
              continue;
            }
            const C2 = read(w2, { base: t3, specifier: e3 });
            return void 0 !== C2.exports && null !== C2.exports ? packageExportsResolve(E2, a2, C2, t3, i2) : "." === a2 ? legacyMainResolve(E2, C2, t3) : new URL(a2, E2);
          } while (w2.length !== y2.length);
        }
        function moduleResolve(e3, t3, i2, n2) {
          void 0 === i2 && (i2 = getConditionsSet());
          const a2 = t3.protocol, c2 = "data:" === a2 || "http:" === a2 || "https:" === a2;
          let l2;
          if ((function(e4) {
            return "" !== e4 && ("/" === e4[0] || (function(e5) {
              if ("." === e5[0]) {
                if (1 === e5.length || "/" === e5[1]) return true;
                if ("." === e5[1] && (2 === e5.length || "/" === e5[2])) return true;
              }
              return false;
            })(e4));
          })(e3)) try {
            l2 = new URL(e3, t3);
          } catch (i3) {
            const n3 = new Tt(e3, t3);
            throw n3.cause = i3, n3;
          }
          else if ("file:" === a2 && "#" === e3[0]) l2 = packageImportsResolve(e3, t3, i2);
          else try {
            l2 = new URL(e3);
          } catch (n3) {
            if (c2 && !Be.builtinModules.includes(e3)) {
              const i3 = new Tt(e3, t3);
              throw i3.cause = n3, i3;
            }
            l2 = packageResolve(e3, t3, i2);
          }
          return Ze.ok(void 0 !== l2, "expected to be defined"), "file:" !== l2.protocol ? l2 : (function(e4, t4) {
            if (null !== Ot.exec(e4.pathname)) throw new Et(e4.pathname, 'must not include encoded "/" or "\\" characters', (0, Qe.fileURLToPath)(t4));
            let i3;
            try {
              i3 = (0, Qe.fileURLToPath)(e4);
            } catch (i4) {
              const n4 = i4;
              throw Object.defineProperty(n4, "input", { value: String(e4) }), Object.defineProperty(n4, "module", { value: String(t4) }), n4;
            }
            const n3 = tryStatSync(i3.endsWith("/") ? i3.slice(-1) : i3);
            if (n3 && n3.isDirectory()) {
              const n4 = new It(i3, (0, Qe.fileURLToPath)(t4));
              throw n4.url = String(e4), n4;
            }
            if (!n3 || !n3.isFile()) {
              const n4 = new wt(i3 || e4.pathname, t4 && (0, Qe.fileURLToPath)(t4), true);
              throw n4.url = String(e4), n4;
            }
            {
              const t5 = (0, $e.realpathSync)(i3), { search: n4, hash: a3 } = e4;
              (e4 = (0, Qe.pathToFileURL)(t5 + (i3.endsWith(et.sep) ? "/" : ""))).search = n4, e4.hash = a3;
            }
            return e4;
          })(l2, t3);
        }
        function fileURLToPath3(e3) {
          return "string" != typeof e3 || e3.startsWith("file://") ? normalizeSlash((0, Qe.fileURLToPath)(e3)) : normalizeSlash(e3);
        }
        function pathToFileURL2(e3) {
          return (0, Qe.pathToFileURL)(fileURLToPath3(e3)).toString();
        }
        const Ut = /* @__PURE__ */ new Set(["node", "import"]), Mt = [".mjs", ".cjs", ".js", ".json"], jt = /* @__PURE__ */ new Set(["ERR_MODULE_NOT_FOUND", "ERR_UNSUPPORTED_DIR_IMPORT", "MODULE_NOT_FOUND", "ERR_PACKAGE_PATH_NOT_EXPORTED"]);
        function _tryModuleResolve(e3, t3, i2) {
          try {
            return moduleResolve(e3, t3, i2);
          } catch (e4) {
            if (!jt.has(e4?.code)) throw e4;
          }
        }
        function _resolve(e3, t3 = {}) {
          if ("string" != typeof e3) {
            if (!(e3 instanceof URL)) throw new TypeError("input must be a `string` or `URL`");
            e3 = fileURLToPath3(e3);
          }
          if (/(?:node|data|http|https):/.test(e3)) return e3;
          if (st.has(e3)) return "node:" + e3;
          if (e3.startsWith("file://") && (e3 = fileURLToPath3(e3)), isAbsolute(e3)) try {
            if ((0, $e.statSync)(e3).isFile()) return pathToFileURL2(e3);
          } catch (e4) {
            if ("ENOENT" !== e4?.code) throw e4;
          }
          const i2 = t3.conditions ? new Set(t3.conditions) : Ut, n2 = (Array.isArray(t3.url) ? t3.url : [t3.url]).filter(Boolean).map((e4) => new URL((function(e5) {
            return "string" != typeof e5 && (e5 = e5.toString()), /(?:node|data|http|https|file):/.test(e5) ? e5 : st.has(e5) ? "node:" + e5 : "file://" + encodeURI(normalizeSlash(e5));
          })(e4.toString())));
          0 === n2.length && n2.push(new URL(pathToFileURL2(process.cwd())));
          const a2 = [...n2];
          for (const e4 of n2) "file:" === e4.protocol && a2.push(new URL("./", e4), new URL(dist_joinURL(e4.pathname, "_index.js"), e4), new URL("node_modules", e4));
          let c2;
          for (const n3 of a2) {
            if (c2 = _tryModuleResolve(e3, n3, i2), c2) break;
            for (const a3 of ["", "/index"]) {
              for (const l2 of t3.extensions || Mt) if (c2 = _tryModuleResolve(dist_joinURL(e3, a3) + l2, n3, i2), c2) break;
              if (c2) break;
            }
            if (c2) break;
          }
          if (!c2) {
            const t4 = new Error(`Cannot find module ${e3} imported from ${a2.join(", ")}`);
            throw t4.code = "ERR_MODULE_NOT_FOUND", t4;
          }
          return pathToFileURL2(c2);
        }
        function resolveSync(e3, t3) {
          return _resolve(e3, t3);
        }
        function resolvePathSync(e3, t3) {
          return fileURLToPath3(resolveSync(e3, t3));
        }
        const Ft = /(?:[\s;]|^)(?:import[\s\w*,{}]*from|import\s*["'*{]|export\b\s*(?:[*{]|default|class|type|function|const|var|let|async function)|import\.meta\b)/m, Bt = /\/\*.+?\*\/|\/\/.*(?=[nr])/g;
        function hasESMSyntax(e3, t3 = {}) {
          return t3.stripComments && (e3 = e3.replace(Bt, "")), Ft.test(e3);
        }
        function escapeStringRegexp(e3) {
          if ("string" != typeof e3) throw new TypeError("Expected a string");
          return e3.replace(/[|\\{}()[\]^$+*?.]/g, "\\$&").replace(/-/g, "\\x2d");
        }
        const $t = /* @__PURE__ */ new Set(["/", "\\", void 0]), qt = /* @__PURE__ */ Symbol.for("pathe:normalizedAlias"), Wt = /[/\\]/;
        function normalizeAliases(e3) {
          if (e3[qt]) return e3;
          const t3 = Object.fromEntries(Object.entries(e3).sort(([e4], [t4]) => (function(e5, t5) {
            return t5.split("/").length - e5.split("/").length;
          })(e4, t4)));
          for (const e4 in t3) for (const i2 in t3) i2 === e4 || e4.startsWith(i2) || t3[e4]?.startsWith(i2) && $t.has(t3[e4][i2.length]) && (t3[e4] = t3[i2] + t3[e4].slice(i2.length));
          return Object.defineProperty(t3, qt, { value: true, enumerable: false }), t3;
        }
        function utils_hasTrailingSlash(e3 = "/") {
          const t3 = e3[e3.length - 1];
          return "/" === t3 || "\\" === t3;
        }
        var Gt = { rE: "2.6.1" };
        const Kt = require("crypto");
        var Ht = __webpack_require__.n(Kt);
        const zt = globalThis.process?.env || /* @__PURE__ */ Object.create(null), Jt = globalThis.process || { env: zt }, Yt = void 0 !== Jt && Jt.env && Jt.env.NODE_ENV || void 0, Qt = [["claude", ["CLAUDECODE", "CLAUDE_CODE"]], ["replit", ["REPL_ID"]], ["gemini", ["GEMINI_CLI"]], ["codex", ["CODEX_SANDBOX", "CODEX_THREAD_ID"]], ["opencode", ["OPENCODE"]], ["pi", [dist_i("PATH", /\.pi[\\/]agent/)]], ["auggie", ["AUGMENT_AGENT"]], ["goose", ["GOOSE_PROVIDER"]], ["devin", [dist_i("EDITOR", /devin/)]], ["cursor", ["CURSOR_AGENT"]], ["kiro", [dist_i("TERM_PROGRAM", /kiro/)]]];
        function dist_i(e3, t3) {
          return () => {
            let i2 = zt[e3];
            return !!i2 && t3.test(i2);
          };
        }
        const Zt = (function() {
          let e3 = zt.AI_AGENT;
          if (e3) return { name: e3.toLowerCase() };
          for (let [e4, t3] of Qt) for (let i2 of t3) if ("string" == typeof i2 ? zt[i2] : i2()) return { name: e4 };
          return {};
        })(), Xt = (Zt.name, Zt.name, [["APPVEYOR"], ["AWS_AMPLIFY", "AWS_APP_ID", { ci: true }], ["AZURE_PIPELINES", "SYSTEM_TEAMFOUNDATIONCOLLECTIONURI"], ["AZURE_STATIC", "INPUT_AZURE_STATIC_WEB_APPS_API_TOKEN"], ["APPCIRCLE", "AC_APPCIRCLE"], ["BAMBOO", "bamboo_planKey"], ["BITBUCKET", "BITBUCKET_COMMIT"], ["BITRISE", "BITRISE_IO"], ["BUDDY", "BUDDY_WORKSPACE_ID"], ["BUILDKITE"], ["CIRCLE", "CIRCLECI"], ["CIRRUS", "CIRRUS_CI"], ["CLOUDFLARE_PAGES", "CF_PAGES", { ci: true }], ["CLOUDFLARE_WORKERS", "WORKERS_CI", { ci: true }], ["GOOGLE_CLOUDRUN", "K_SERVICE"], ["GOOGLE_CLOUDRUN_JOB", "CLOUD_RUN_JOB"], ["CODEBUILD", "CODEBUILD_BUILD_ARN"], ["CODEFRESH", "CF_BUILD_ID"], ["DRONE"], ["DRONE", "DRONE_BUILD_EVENT"], ["DSARI"], ["GITHUB_ACTIONS"], ["GITLAB", "GITLAB_CI"], ["GITLAB", "CI_MERGE_REQUEST_ID"], ["GOCD", "GO_PIPELINE_LABEL"], ["LAYERCI"], ["JENKINS", "JENKINS_URL"], ["HUDSON", "HUDSON_URL"], ["MAGNUM"], ["NETLIFY"], ["NETLIFY", "NETLIFY_LOCAL", { ci: false }], ["NEVERCODE"], ["RENDER"], ["SAIL", "SAILCI"], ["SEMAPHORE"], ["SCREWDRIVER"], ["SHIPPABLE"], ["SOLANO", "TDDIUM"], ["STRIDER"], ["TEAMCITY", "TEAMCITY_VERSION"], ["TRAVIS"], ["VERCEL", "NOW_BUILDER"], ["VERCEL", "VERCEL", { ci: false }], ["VERCEL", "VERCEL_ENV", { ci: false }], ["APPCENTER", "APPCENTER_BUILD_ID"], ["CODESANDBOX", "CODESANDBOX_SSE", { ci: false }], ["CODESANDBOX", "CODESANDBOX_HOST", { ci: false }], ["STACKBLITZ"], ["STORMKIT"], ["CLEAVR"], ["ZEABUR"], ["CODESPHERE", "CODESPHERE_APP_ID", { ci: true }], ["RAILWAY", "RAILWAY_PROJECT_ID"], ["RAILWAY", "RAILWAY_SERVICE_ID"], ["DENO-DEPLOY", "DENO_DEPLOY"], ["DENO-DEPLOY", "DENO_DEPLOYMENT_ID"], ["FIREBASE_APP_HOSTING", "FIREBASE_APP_HOSTING", { ci: true }], ["EDGEONE_PAGES", "EO_PAGES_CI", { ci: true }]]);
        const ei = (function() {
          for (let e3 of Xt) if (zt[e3[1] || e3[0]]) return { name: e3[0].toLowerCase(), ...e3[2] };
          return "/bin/jsh" === zt.SHELL && Jt.versions?.webcontainer ? { name: "stackblitz", ci: false } : { name: "", ci: false };
        })(), ti = (ei.name, Jt.platform || ""), ii = !!zt.CI || false !== ei.ci, si = !!Jt.stdout?.isTTY, ri = (zt.DEBUG, "test" === Yt || !!zt.TEST), ni = ("production" === Yt || zt.MODE, "dev" === Yt || "development" === Yt || zt.MODE, zt.MINIMAL, /^win/i.test(ti)), ai = (/^linux/i.test(ti), /^darwin/i.test(ti), !zt.NO_COLOR && (!!zt.FORCE_COLOR || (si || ni) && zt.TERM), (Jt.versions?.node || "").replace(/^v/, "") || null), oi = (Number(ai?.split(".")[0]), !!Jt?.versions?.node), ci = "Bun" in globalThis, hi = "Deno" in globalThis, li = "fastly" in globalThis, pi = [["Netlify" in globalThis, "netlify"], ["EdgeRuntime" in globalThis, "edge-light"], ["Cloudflare-Workers" === globalThis.navigator?.userAgent, "workerd"], [li, "fastly"], [hi, "deno"], [ci, "bun"], [oi, "node"]];
        !(function() {
          let e3 = pi.find((e4) => e4[0]);
          if (e3) e3[1];
        })();
        const ui = require("tty"), di = ui?.WriteStream?.prototype?.hasColors?.() ?? false, base_format = (e3, t3) => {
          if (!di) return (e4) => e4;
          const i2 = `\x1B[${e3}m`, n2 = `\x1B[${t3}m`;
          return (e4) => {
            const a2 = e4 + "";
            let c2 = a2.indexOf(n2);
            if (-1 === c2) return i2 + a2 + n2;
            let l2 = i2, y2 = 0;
            const E2 = (22 === t3 ? n2 : "") + i2;
            for (; -1 !== c2; ) l2 += a2.slice(y2, c2) + E2, y2 = c2 + n2.length, c2 = a2.indexOf(n2, y2);
            return l2 += a2.slice(y2) + n2, l2;
          };
        }, fi = (base_format(0, 0), base_format(1, 22), base_format(2, 22), base_format(3, 23), base_format(4, 24), base_format(53, 55), base_format(7, 27), base_format(8, 28), base_format(9, 29), base_format(30, 39), base_format(31, 39)), mi = base_format(32, 39), gi = base_format(33, 39), xi = base_format(34, 39), vi = (base_format(35, 39), base_format(36, 39)), yi = (base_format(37, 39), base_format(90, 39));
        base_format(40, 49), base_format(41, 49), base_format(42, 49), base_format(43, 49), base_format(44, 49), base_format(45, 49), base_format(46, 49), base_format(47, 49), base_format(100, 49), base_format(91, 39), base_format(92, 39), base_format(93, 39), base_format(94, 39), base_format(95, 39), base_format(96, 39), base_format(97, 39), base_format(101, 49), base_format(102, 49), base_format(103, 49), base_format(104, 49), base_format(105, 49), base_format(106, 49), base_format(107, 49);
        function isDir(e3) {
          if ("string" != typeof e3 || e3.startsWith("file://")) return false;
          try {
            return (0, $e.lstatSync)(e3).isDirectory();
          } catch {
            return false;
          }
        }
        function utils_hash(e3, t3 = 8) {
          return ((function() {
            if (void 0 !== Ei) return Ei;
            try {
              return Ei = !!Ht().getFips?.(), Ei;
            } catch {
              return Ei = false, Ei;
            }
          })() ? Ht().createHash("sha256") : Ht().createHash("md5")).update(e3).digest("hex").slice(0, t3);
        }
        const _i = { true: mi("true"), false: gi("false"), "[rebuild]": gi("[rebuild]"), "[esm]": xi("[esm]"), "[cjs]": mi("[cjs]"), "[import]": xi("[import]"), "[require]": mi("[require]"), "[native]": vi("[native]"), "[transpile]": gi("[transpile]"), "[fallback]": fi("[fallback]"), "[unknown]": fi("[unknown]"), "[hit]": mi("[hit]"), "[miss]": gi("[miss]"), "[json]": mi("[json]"), "[data]": mi("[data]") };
        function debug(e3, ...t3) {
          if (!e3.opts.debug) return;
          const i2 = process.cwd();
          console.log(yi(["[jiti]", ...t3.map((e4) => e4 in _i ? _i[e4] : "string" != typeof e4 ? JSON.stringify(e4) : e4.replace(i2, "."))].join(" ")));
        }
        function jitiInteropDefault(e3, t3) {
          return e3.opts.interopDefault ? (function(e4) {
            const t4 = typeof e4;
            if (null === e4 || "object" !== t4 && "function" !== t4) return e4;
            const i2 = e4.default, n2 = typeof i2, a2 = null == i2, c2 = "object" === n2 || "function" === n2;
            if (a2 && e4 instanceof Promise) return e4;
            const l2 = "function" === n2 && "function" !== t4, y2 = c2 && !(i2 instanceof Promise), E2 = /* @__PURE__ */ new Map();
            return new Proxy(e4, { get(t5, n3) {
              if (E2.has(n3)) return E2.get(n3);
              let c3;
              return "__esModule" === n3 ? c3 = true : "default" === n3 ? c3 = a2 ? e4 : "function" == typeof i2?.default && e4.__esModule ? i2.default : i2 : n3 in t5 ? c3 = t5[n3] : y2 && (c3 = i2[n3], "function" == typeof c3 && (c3 = c3.bind(i2))), E2.set(n3, c3), c3;
            }, apply: l2 ? (e5, t5, n3) => Reflect.apply(i2, t5, n3) : void 0 });
          })(t3) : t3;
        }
        let Ei;
        function _booleanEnv(e3, t3) {
          const i2 = _jsonEnv(e3, t3);
          return Boolean(i2);
        }
        function _jsonEnv(e3, t3, i2) {
          const n2 = process.env[e3];
          if (!(e3 in process.env)) return t3;
          try {
            return JSON.parse(n2);
          } catch {
            return i2 ? n2 : t3;
          }
        }
        const bi = /\.(c|m)?j(sx?)$/, ki = /\.(c|m)?t(sx?)$/;
        function jitiResolve(e3, t3, i2) {
          let n2, a2;
          if (e3.isNativeRe.test(t3)) return t3;
          if (e3.resolveTsConfigPaths && !i2.skipTsConfigPaths) {
            const n3 = e3.resolveTsConfigPaths(t3);
            for (const t4 of n3) {
              const n4 = jitiResolve(e3, t4, { ...i2, try: true, skipTsConfigPaths: true });
              if (n4) return n4;
            }
          }
          e3.alias && (t3 = (function(e4, t4) {
            const i3 = pathe_M_eThtNZ_normalizeWindowsPath(e4);
            t4 = normalizeAliases(t4);
            for (const [e5, n3] of Object.entries(t4)) {
              if (!i3.startsWith(e5)) continue;
              const t5 = utils_hasTrailingSlash(e5) ? e5.slice(0, -1) : e5;
              if (utils_hasTrailingSlash(i3[t5.length])) return pathe_M_eThtNZ_join(n3, i3.slice(e5.length));
            }
            return i3;
          })(t3, e3.alias));
          let c2 = i2?.parentURL || e3.url;
          isDir(c2) && (c2 = pathe_M_eThtNZ_join(c2, "_index.js"));
          const l2 = (i2?.async ? [i2?.conditions, ["node", "import"], ["node", "require"]] : [i2?.conditions, ["node", "require"], ["node", "import"]]).filter(Boolean);
          for (const i3 of l2) {
            try {
              n2 = resolvePathSync(t3, { url: c2, conditions: i3, extensions: e3.opts.extensions });
            } catch (e4) {
              a2 = e4;
            }
            if (n2) return n2;
          }
          try {
            return e3.nativeRequire.resolve(t3, { paths: i2.paths });
          } catch (e4) {
            a2 = e4;
          }
          for (const a3 of e3.additionalExts) {
            if (n2 = tryNativeRequireResolve(e3, t3 + a3, c2, i2) || tryNativeRequireResolve(e3, t3 + "/index" + a3, c2, i2), n2) return n2;
            if ((ki.test(e3.filename) || ki.test(e3.parentModule?.filename || "") || bi.test(t3)) && (n2 = tryNativeRequireResolve(e3, t3.replace(bi, ".$1t$2"), c2, i2), n2)) return n2;
          }
          if (!i2?.try) throw a2;
        }
        function tryNativeRequireResolve(e3, t3, i2, n2) {
          try {
            return e3.nativeRequire.resolve(t3, { ...n2, paths: [pathe_M_eThtNZ_dirname(fileURLToPath3(i2)), ...n2?.paths || []] });
          } catch {
          }
        }
        const wi = require("fs/promises"), Ci = require("perf_hooks"), Si = require("vm");
        var Ii = __webpack_require__.n(Si);
        function jitiRequire(e3, t3, i2) {
          const n2 = e3.parentCache || {};
          if (t3.startsWith("node:")) return nativeImportOrRequire(e3, t3, i2.async);
          if (t3.startsWith("file:")) t3 = (0, Qe.fileURLToPath)(t3);
          else if (t3.startsWith("data:")) {
            if (!i2.async) throw new Error("`data:` URLs are only supported in ESM context. Use `import` or `jiti.import` instead.");
            return debug(e3, "[native]", "[data]", "[import]", t3), nativeImportOrRequire(e3, t3, true);
          }
          if (Be.builtinModules.includes(t3) || ".pnp.js" === t3) return nativeImportOrRequire(e3, t3, i2.async);
          if (e3.opts.virtualModules && t3 in e3.opts.virtualModules) {
            debug(e3, "[virtual]", t3);
            const n3 = e3.opts.virtualModules[t3];
            return i2.async ? Promise.resolve(jitiInteropDefault(e3, n3)) : jitiInteropDefault(e3, n3);
          }
          if (e3.opts.tryNative && !e3.opts.transformOptions) try {
            if (!(t3 = jitiResolve(e3, t3, i2)) && i2.try) return;
            if (debug(e3, "[try-native]", i2.async && e3.nativeImport ? "[import]" : "[require]", t3), i2.async && e3.nativeImport) return e3.nativeImport(t3).then((i3) => (false === e3.opts.moduleCache && delete e3.nativeRequire.cache[t3], jitiInteropDefault(e3, i3))).catch((n3) => (debug(e3, `[try-native] Using fallback for ${t3} because of an error:`, n3), jitiRequire({ ...e3, opts: { ...e3.opts, tryNative: false } }, t3, i2)));
            {
              const i3 = e3.nativeRequire(t3);
              return false === e3.opts.moduleCache && delete e3.nativeRequire.cache[t3], jitiInteropDefault(e3, i3);
            }
          } catch (i3) {
            debug(e3, `[try-native] Using fallback for ${t3} because of an error:`, i3);
          }
          const a2 = jitiResolve(e3, t3, i2);
          if (!a2 && i2.try) return;
          const c2 = extname2(a2);
          if (".json" === c2) {
            debug(e3, "[json]", a2);
            const t4 = e3.nativeRequire(a2);
            return t4 && !("default" in t4) && Object.defineProperty(t4, "default", { value: t4, enumerable: false }), t4;
          }
          if (c2 && !e3.opts.extensions.includes(c2)) return debug(e3, "[native]", "[unknown]", i2.async ? "[import]" : "[require]", a2), nativeImportOrRequire(e3, a2, i2.async);
          if (e3.isNativeRe.test(a2)) return debug(e3, "[native]", i2.async ? "[import]" : "[require]", a2), nativeImportOrRequire(e3, a2, i2.async);
          if (n2[a2]) return jitiInteropDefault(e3, n2[a2]?.exports);
          if (e3.opts.moduleCache) {
            const t4 = e3.nativeRequire.cache[a2];
            if (t4?.loaded) return jitiInteropDefault(e3, t4.exports);
          }
          const l2 = (0, $e.readFileSync)(a2, "utf8");
          return eval_evalModule(e3, l2, { id: t3, filename: a2, ext: c2, cache: n2, async: i2.async });
        }
        function nativeImportOrRequire(e3, t3, i2) {
          return i2 && e3.nativeImport ? e3.nativeImport((function(e4) {
            return ni && isAbsolute(e4) ? pathToFileURL2(e4) : e4;
          })(t3)).then((t4) => jitiInteropDefault(e3, t4)) : jitiInteropDefault(e3, e3.nativeRequire(t3));
        }
        const Ti = "9";
        function getCache(e3, t3, i2) {
          if (!e3.opts.fsCache || !t3.filename) return i2();
          const n2 = ` /* v${Ti}-${utils_hash(t3.source, 16)} */
`;
          let a2 = `${basename(pathe_M_eThtNZ_dirname(t3.filename))}-${(function(e4) {
            const t4 = e4.split(Wt).pop();
            if (!t4) return;
            const i3 = t4.lastIndexOf(".");
            return i3 <= 0 ? t4 : t4.slice(0, i3);
          })(t3.filename)}` + (e3.opts.sourceMaps ? "+map" : "") + (t3.interopDefault ? ".i" : "") + `.${utils_hash(t3.filename)}` + (t3.async ? ".mjs" : ".cjs");
          t3.jsx && t3.filename.endsWith("x") && (a2 += "x");
          const c2 = e3.opts.fsCache, l2 = pathe_M_eThtNZ_join(c2, a2);
          if (!e3.opts.rebuildFsCache && (0, $e.existsSync)(l2)) {
            const i3 = (0, $e.readFileSync)(l2, "utf8");
            if (i3.endsWith(n2)) return debug(e3, "[cache]", "[hit]", t3.filename, "~>", l2), i3;
          }
          debug(e3, "[cache]", "[miss]", t3.filename);
          const y2 = i2();
          return y2.includes("__JITI_ERROR__") || ((0, $e.writeFileSync)(l2, y2 + n2, "utf8"), debug(e3, "[cache]", "[store]", t3.filename, "~>", l2)), y2;
        }
        function prepareCacheDir(t3) {
          if (true === t3.opts.fsCache && (t3.opts.fsCache = (function(t4) {
            const i2 = t4.filename && pathe_M_eThtNZ_resolve(t4.filename, "../node_modules");
            if (i2 && (0, $e.existsSync)(i2)) return pathe_M_eThtNZ_join(i2, ".cache/jiti");
            let n2 = (0, e2.tmpdir)();
            if (process.env.TMPDIR && n2 === process.cwd() && !process.env.JITI_RESPECT_TMPDIR_ENV) {
              const t5 = process.env.TMPDIR;
              delete process.env.TMPDIR, n2 = (0, e2.tmpdir)(), process.env.TMPDIR = t5;
            }
            return pathe_M_eThtNZ_join(n2, "jiti");
          })(t3)), t3.opts.fsCache) try {
            if ((0, $e.mkdirSync)(t3.opts.fsCache, { recursive: true }), !(function(e3) {
              try {
                return (0, $e.accessSync)(e3, $e.constants.W_OK), true;
              } catch {
                return false;
              }
            })(t3.opts.fsCache)) throw new Error("directory is not writable!");
          } catch (e3) {
            debug(t3, "Error creating cache directory at ", t3.opts.fsCache, e3), t3.opts.fsCache = false;
          }
        }
        function transform(e3, t3) {
          let i2 = getCache(e3, t3, () => {
            const i3 = e3.opts.transform({ ...e3.opts.transformOptions, babel: { ...e3.opts.sourceMaps ? { sourceFileName: t3.filename, sourceMaps: "inline" } : {}, ...e3.opts.transformOptions?.babel }, interopDefault: e3.opts.interopDefault, ...t3 });
            return i3.error && e3.opts.debug && debug(e3, i3.error), i3.code;
          });
          return i2.startsWith("#!") && (i2 = "// " + i2), i2;
        }
        function eval_evalModule(t3, i2, n2 = {}) {
          const a2 = n2.id || (n2.filename ? basename(n2.filename) : `_jitiEval.${n2.ext || (n2.async ? "mjs" : "js")}`), c2 = n2.filename || jitiResolve(t3, a2, { async: n2.async }), l2 = n2.ext || extname2(c2), y2 = n2.cache || t3.parentCache || {}, E2 = /\.[cm]?tsx?$/.test(l2), w2 = ".mjs" === l2 || ".js" === l2 && "module" === (function(e3) {
            for (; e3 && "." !== e3 && "/" !== e3; ) {
              e3 = pathe_M_eThtNZ_join(e3, "..");
              try {
                const t4 = (0, $e.readFileSync)(pathe_M_eThtNZ_join(e3, "package.json"), "utf8");
                try {
                  return JSON.parse(t4);
                } catch {
                }
                break;
              } catch {
              }
            }
          })(c2)?.type, C2 = ".cjs" === l2, S2 = n2.forceTranspile ?? (!C2 && !(w2 && n2.async) && (E2 || w2 || t3.isTransformRe.test(c2) || hasESMSyntax(i2))), I2 = Ci.performance.now();
          if (S2) {
            i2 = transform(t3, { filename: c2, source: i2, ts: E2, async: n2.async ?? false, jsx: t3.opts.jsx });
            const e3 = Math.round(1e3 * (Ci.performance.now() - I2)) / 1e3;
            debug(t3, "[transpile]", n2.async ? "[esm]" : "[cjs]", c2, `(${e3}ms)`);
          } else {
            if (debug(t3, "[native]", n2.async ? "[import]" : "[require]", c2), n2.async) return Promise.resolve(nativeImportOrRequire(t3, c2, n2.async)).catch((e3) => (debug(t3, "Native import error:", e3), debug(t3, "[fallback]", c2), eval_evalModule(t3, i2, { ...n2, forceTranspile: true })));
            try {
              return nativeImportOrRequire(t3, c2, n2.async);
            } catch (e3) {
              debug(t3, "Native require error:", e3), debug(t3, "[fallback]", c2), i2 = transform(t3, { filename: c2, source: i2, ts: E2, async: n2.async ?? false, jsx: t3.opts.jsx });
            }
          }
          const N2 = new Be.Module(c2);
          N2.filename = c2, t3.parentModule && (N2.parent = t3.parentModule, Array.isArray(t3.parentModule.children) && !t3.parentModule.children.includes(N2) && t3.parentModule.children.push(N2));
          const O2 = createJiti2(c2, t3.opts, { parentModule: N2, parentCache: y2, nativeImport: t3.nativeImport, onError: t3.onError, createRequire: t3.createRequire }, true);
          let j2;
          N2.require = O2, N2.path = pathe_M_eThtNZ_dirname(c2), N2.paths = Be.Module._nodeModulePaths(N2.path), y2[c2] = N2, t3.opts.moduleCache && (t3.nativeRequire.cache[c2] = N2);
          const F2 = (function(e3, t4) {
            return `(${t4?.async ? "async " : ""}function (exports, require, module, __filename, __dirname, jitiImport, jitiESMResolve) { ${e3}
});`;
          })(i2, { async: n2.async });
          try {
            j2 = Ii().runInThisContext(F2, { filename: c2, lineOffset: 0, displayErrors: false });
          } catch (i3) {
            "SyntaxError" === i3.name && n2.async && t3.nativeImport ? (debug(t3, "[esm]", "[import]", "[fallback]", c2), j2 = (function(t4, i4, n3, a3, c3) {
              const l3 = `export default ${i4}`, y3 = c3 ? void 0 : `data:text/javascript;base64,${Buffer.from(l3).toString("base64")}`;
              return (...i5) => {
                let c4;
                const importViaTempFile = () => (c4 = (function(t5, i6) {
                  const n4 = pathe_M_eThtNZ_join((0, e2.tmpdir)(), "jiti-esm");
                  try {
                    (0, $e.mkdirSync)(n4, { recursive: true });
                  } catch {
                  }
                  const a4 = pathe_M_eThtNZ_join(n4, `${basename(i6, extname2(i6))}-${Date.now()}-${Math.random().toString(36).slice(2)}.mjs`);
                  return (0, $e.writeFileSync)(a4, t5), a4;
                })(l3, n3), debug(t4, "[esm]", "[tempfile]", c4), a3(pathToFileURL2(c4))), E3 = y3 ? a3(y3).catch((e3) => {
                  if ("ENAMETOOLONG" !== e3?.code) throw e3;
                  return importViaTempFile();
                }) : importViaTempFile();
                return E3.then((e3) => e3.default(...i5)).finally(() => {
                  c4 && (0, wi.unlink)(c4).catch(() => {
                  });
                });
              };
            })(t3, F2, c2, t3.nativeImport, t3.opts.esmEvalTempFile)) : (t3.opts.moduleCache && delete t3.nativeRequire.cache[c2], t3.onError(i3));
          }
          let B2;
          try {
            B2 = j2(N2.exports, N2.require, N2, N2.filename, pathe_M_eThtNZ_dirname(N2.filename), O2.import, O2.esmResolve);
          } catch (e3) {
            t3.opts.moduleCache && delete t3.nativeRequire.cache[c2], t3.onError(e3);
          }
          function next() {
            if (N2.exports && N2.exports.__JITI_ERROR__) {
              const { filename: e3, line: i3, column: n3, code: a3, message: c3 } = N2.exports.__JITI_ERROR__, l3 = new Error(`${a3}: ${c3} 
 ${`${e3}:${i3}:${n3}`}`);
              Error.captureStackTrace(l3, jitiRequire), t3.onError(l3);
            }
            N2.loaded = true;
            return jitiInteropDefault(t3, N2.exports);
          }
          return n2.async ? Promise.resolve(B2).then(next) : next();
        }
        const Ri = "win32" === (0, e2.platform)();
        function createJiti2(e3, t3 = {}, i2, n2 = false) {
          const a2 = n2 ? t3 : (function(e4) {
            const t4 = { fsCache: _booleanEnv("JITI_FS_CACHE", _booleanEnv("JITI_CACHE", true)), rebuildFsCache: _booleanEnv("JITI_REBUILD_FS_CACHE", false), moduleCache: _booleanEnv("JITI_MODULE_CACHE", _booleanEnv("JITI_REQUIRE_CACHE", true)), debug: _booleanEnv("JITI_DEBUG", false), sourceMaps: _booleanEnv("JITI_SOURCE_MAPS", false), interopDefault: _booleanEnv("JITI_INTEROP_DEFAULT", true), extensions: _jsonEnv("JITI_EXTENSIONS", [".js", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts", ".mtsx", ".ctsx"]), alias: _jsonEnv("JITI_ALIAS", {}), nativeModules: _jsonEnv("JITI_NATIVE_MODULES", []), transformModules: _jsonEnv("JITI_TRANSFORM_MODULES", []), tryNative: _jsonEnv("JITI_TRY_NATIVE", "Bun" in globalThis), esmEvalTempFile: _booleanEnv("JITI_ESM_EVAL_TEMP_FILE", false), jsx: _booleanEnv("JITI_JSX", false), tsconfigPaths: _jsonEnv("JITI_TSCONFIG_PATHS", false, true) };
            t4.jsx && t4.extensions.push(".jsx", ".tsx");
            const i3 = {};
            return void 0 !== e4.cache && (i3.fsCache = e4.cache), void 0 !== e4.requireCache && (i3.moduleCache = e4.requireCache), { ...t4, ...i3, ...e4 };
          })(t3);
          "string" == typeof e3 && e3.startsWith("file://") && (e3 = fileURLToPath3(e3));
          const c2 = a2.alias && Object.keys(a2.alias).length > 0 ? normalizeAliases(a2.alias || {}) : void 0;
          let l2;
          if (a2.tsconfigPaths) {
            const { getTsconfig: t4, createPathsMatcher: i3 } = __webpack_require__("./node_modules/.pnpm/get-tsconfig@4.14.0/node_modules/get-tsconfig/dist/index.cjs"), n3 = t4("string" == typeof a2.tsconfigPaths ? a2.tsconfigPaths : pathe_M_eThtNZ_dirname(e3));
            n3 && (l2 = i3(n3));
          }
          const y2 = ["typescript", "jiti", ...a2.nativeModules || []], E2 = new RegExp(`node_modules/(${y2.map((e4) => escapeStringRegexp(e4)).join("|")})/`), w2 = [...a2.transformModules || []], C2 = new RegExp(`node_modules/(${w2.map((e4) => escapeStringRegexp(e4)).join("|")})/`);
          e3 || (e3 = process.cwd()), !n2 && isDir(e3) && (e3 = pathe_M_eThtNZ_join(e3, "_index.js"));
          const S2 = pathToFileURL2(e3), I2 = [...a2.extensions].filter((e4) => ".js" !== e4), N2 = i2.createRequire(Ri ? e3.replace(/\//g, "\\") : e3), O2 = { filename: e3, url: S2, opts: a2, alias: c2, resolveTsConfigPaths: l2, nativeModules: y2, transformModules: w2, isNativeRe: E2, isTransformRe: C2, additionalExts: I2, nativeRequire: N2, onError: i2.onError, parentModule: i2.parentModule, parentCache: i2.parentCache, nativeImport: i2.nativeImport, createRequire: i2.createRequire };
          n2 || debug(O2, "[init]", ...[["version:", Gt.rE], ["module-cache:", a2.moduleCache], ["fs-cache:", a2.fsCache], ["rebuild-fs-cache:", a2.rebuildFsCache], ["interop-defaults:", a2.interopDefault]].flat()), n2 || prepareCacheDir(O2);
          const j2 = Object.assign(function(e4) {
            return jitiRequire(O2, e4, { async: false });
          }, { cache: a2.moduleCache ? N2.cache : /* @__PURE__ */ Object.create(null), extensions: N2.extensions, main: N2.main, options: a2, resolve: Object.assign(function(e4, t4) {
            return jitiResolve(O2, e4, { ...t4, async: false });
          }, { paths: N2.resolve.paths }), transform: (e4) => transform(O2, e4), evalModule: (e4, t4) => eval_evalModule(O2, e4, t4), async import(e4, t4) {
            const i3 = await jitiRequire(O2, e4, { ...t4, async: true });
            return t4?.default ? i3?.default ?? i3 : i3;
          }, esmResolve(e4, t4) {
            "string" == typeof t4 && (t4 = { parentURL: t4 });
            const i3 = jitiResolve(O2, e4, { parentURL: S2, ...t4, async: true });
            return !i3 || "string" != typeof i3 || i3.startsWith("file://") ? i3 : pathToFileURL2(i3);
          } });
          return j2;
        }
      })(), module2.exports = i.default;
    })();
  }
});

// ../../node_modules/jiti/lib/jiti.mjs
var jiti_exports = {};
__export(jiti_exports, {
  createJiti: () => createJiti,
  default: () => jiti_default
});
function onError(err) {
  throw err;
}
function lazyTransform(...args2) {
  if (!_transform) {
    _transform = (0, import_node_module.createRequire)(importMetaUrl)("../dist/babel.cjs");
  }
  return _transform(...args2);
}
function createJiti(id, opts = {}) {
  if (!opts.transform) {
    opts = { ...opts, transform: lazyTransform };
  }
  return (0, import_jiti.default)(id, opts, {
    onError,
    nativeImport,
    createRequire: import_node_module.createRequire
  });
}
var import_node_module, import_jiti, nativeImport, _transform, jiti_default;
var init_jiti = __esm({
  "../../node_modules/jiti/lib/jiti.mjs"() {
    "use strict";
    init_cjs_shims();
    import_node_module = require("module");
    import_jiti = __toESM(require_jiti(), 1);
    nativeImport = (id) => import(id);
    jiti_default = createJiti;
  }
});

// src/harness/runner.ts
init_cjs_shims();
var import_node_fs5 = require("fs");

// src/harness/core/index.ts
init_cjs_shims();

// src/harness/core/backend.ts
init_cjs_shims();

// src/harness/core/db.ts
init_cjs_shims();
var DbError = class extends Error {
  constructor(message, code = "DB_ERROR") {
    super(message);
    this.code = code;
  }
  code;
};
var REDACTED = "\u2022\u2022\u2022 masked";
var DEFAULT_PAGE_SIZE = 100;
var MAX_PAGE_SIZE = 500;
var APPEND_ONLY_ERROR = "This table is append-only: rows can be inserted and read but never updated or deleted.";
var INSERT_OUT_OF_SCOPE = "You can't add this row because you wouldn't be able to see it.";
var UPDATE_OUT_OF_SCOPE = "You can't save this change because the row would no longer match what you're allowed to change.";
var FILE_TYPES = /* @__PURE__ */ new Set(["FILE", "IMAGE", "VIDEO", "AUDIO"]);
var RESERVED = ["id", "created_at", "updated_at"];
function tableDefOf(raw, id) {
  const schema = raw.schema ?? {};
  const rawColumns = schema.columnDefinitions ?? raw.columns ?? [];
  const columns = rawColumns.map((c) => {
    const d = c.defaultValue ?? c.default;
    const col = {
      name: String(c.columnName ?? c.name),
      type: String(c.columnType ?? c.type ?? "SHORT_TEXT"),
      required: c.required === true || c.nullable === false,
      defaultValue: d && typeof d === "object" && !Array.isArray(d) ? cellValue(d) : d ?? null,
      masked: c.masked === true
    };
    const options = c.allowedValues ?? c.options;
    if (Array.isArray(options)) col.options = options.map(String);
    return col;
  });
  return {
    logicalId: String(raw.logicalId),
    id,
    name: String(schema.tableName ?? raw.name ?? raw.logicalId),
    columns,
    byName: new Map(columns.map((c) => [c.name, c])),
    appendOnly: schema.appendOnly === true || raw.appendOnly === true,
    ...schema.rowShares ? { rowShares: { group: schema.rowShares.group, groupColumn: schema.rowShares.groupColumn } } : {}
  };
}
function cellValue(c) {
  if (c === null || typeof c !== "object") return c ?? null;
  for (const k of ["textValue", "integerValue", "floatValue", "booleanValue", "multiSelectValue", "filePath"]) {
    if (c[k] !== void 0 && c[k] !== null) return c[k];
  }
  return null;
}
function coerce(table, col, value) {
  if (value === null || value === void 0) return null;
  const bad = (want) => new DbError(`Column '${col.name}' of ${table.logicalId} needs ${want}, got ${JSON.stringify(value)}.`, "BAD_VALUE");
  if (col.type === "INTEGER") {
    const n = typeof value === "string" && value.trim() !== "" ? Number(value) : value;
    if (typeof n !== "number" || !Number.isInteger(n)) throw bad("a whole number");
    return n;
  }
  if (col.type === "FLOAT") {
    const n = typeof value === "string" && value.trim() !== "" ? Number(value) : value;
    if (typeof n !== "number" || !Number.isFinite(n)) throw bad("a number");
    return n;
  }
  if (col.type === "BOOLEAN") {
    if (value === true || value === "true") return true;
    if (value === false || value === "false") return false;
    throw bad("true or false");
  }
  if (col.type === "MULTI_SELECT") {
    const list = Array.isArray(value) ? value.map(String) : [String(value)];
    for (const v of list) if (col.options && !col.options.includes(v)) throw bad(`one of ${col.options.join(", ")}`);
    return list;
  }
  if (typeof value === "object") throw bad("text");
  const text = String(value);
  if (col.type === "SINGLE_SELECT" && col.options && !col.options.includes(text)) throw bad(`one of ${col.options.join(", ")}`);
  return text;
}
function toCell(col, value) {
  const cell = { columnType: col.type };
  if (value === null || value === void 0) return cell;
  if (col.type === "INTEGER") cell.integerValue = value;
  else if (col.type === "FLOAT") cell.floatValue = value;
  else if (col.type === "BOOLEAN") cell.booleanValue = value;
  else if (col.type === "MULTI_SELECT") cell.multiSelectValue = value;
  else if (FILE_TYPES.has(col.type)) cell.filePath = value;
  else cell.textValue = value;
  return cell;
}
function escapeRe(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}
function likeRe(pattern, flags) {
  return new RegExp(`^${escapeRe(pattern).replace(/%/g, "[\\s\\S]*").replace(/_/g, "[\\s\\S]")}$`, flags);
}
function compare(a, b) {
  if (typeof a === "number" || typeof b === "number") {
    const x = Number(a);
    const y = Number(b);
    if (!Number.isNaN(x) && !Number.isNaN(y)) return x - y;
  }
  const s = String(a);
  const t = String(b);
  return s < t ? -1 : s > t ? 1 : 0;
}
var same = (a, b) => a === b || String(a) === String(b);
function reservedValue(row, column) {
  return column === "id" ? row.id : column === "created_at" ? row.createdAt : column === "updated_at" ? row.updatedAt : row.values[column];
}
function matches(row, table, c) {
  const v = reservedValue(row, c.columnName);
  const empty = v === null || v === void 0;
  const list = () => Array.isArray(c.value) ? c.value : [c.value];
  const any = (f) => Array.isArray(v) ? v.some(f) : f(v);
  switch (String(c.operator).toUpperCase()) {
    case "EQUALS":
      return !empty && any((x) => same(x, c.value));
    case "NOT_EQUALS":
      return !empty && !any((x) => same(x, c.value));
    case "GREATER_THAN":
      return !empty && compare(v, c.value) > 0;
    case "LESS_THAN":
      return !empty && compare(v, c.value) < 0;
    case "GREATER_THAN_OR_EQUAL":
      return !empty && compare(v, c.value) >= 0;
    case "LESS_THAN_OR_EQUAL":
      return !empty && compare(v, c.value) <= 0;
    case "LIKE":
      return !empty && likeRe(String(c.value), "").test(String(v));
    case "ILIKE":
      return !empty && likeRe(String(c.value), "i").test(String(v));
    case "CONTAINS":
      return !empty && String(v).includes(String(c.value));
    case "STARTS_WITH":
      return !empty && String(v).startsWith(String(c.value));
    case "ENDS_WITH":
      return !empty && String(v).endsWith(String(c.value));
    case "ICONTAINS":
      return !empty && String(v).toLowerCase().includes(String(c.value).toLowerCase());
    case "IN":
      return !empty && list().some((x) => any((y) => same(y, x)));
    case "NOT_IN":
      return !empty && !list().some((x) => any((y) => same(y, x)));
    case "BETWEEN":
      return !empty && compare(v, list()[0]) >= 0 && compare(v, list()[1]) <= 0;
    case "IS_NULL":
      return empty;
    case "IS_NOT_NULL":
      return !empty;
    default:
      throw new DbError(`Unknown operator "${c.operator}" on ${table.logicalId}.${c.columnName}.`, "BAD_OPERATOR");
  }
}
function rowMatches(row, table, p) {
  const groups = p.whereGroups ?? [];
  if (!groups.length) return true;
  const one = (g) => {
    const conds = g.conditions ?? [];
    if (!conds.length) return true;
    return String(g.logicalOperator ?? "AND").toUpperCase() === "OR" ? conds.some((c) => matches(row, table, c)) : conds.every((c) => matches(row, table, c));
  };
  return String(p.groupsLogicalOperator ?? "AND").toUpperCase() === "OR" ? groups.some(one) : groups.every(one);
}
function normalizePredicate(p, where) {
  if (p === null || p === void 0) return null;
  if (typeof p !== "object") throw new DbError(`${where}: a row predicate must be an object.`, "BAD_PREDICATE");
  if (p.kind === "ROW_SHARE") return { whereGroups: [], rowShare: { keys: [] } };
  if (p.kind !== void 0) throw new DbError(`${where}: row predicate kind "${String(p.kind)}" isn't one a project can use.`, "BAD_PREDICATE");
  if (p.whereGroups) return p.whereGroups.length ? p : null;
  if (p.column === void 0) throw new DbError(`${where}: a row predicate needs column and equals (or whereGroups).`, "BAD_PREDICATE");
  const condition = p.equals !== void 0 ? { columnName: p.column, operator: "EQUALS", value: p.equals } : { columnName: p.column, operator: String(p.operator ?? "EQUALS"), value: p.value };
  return { whereGroups: [{ logicalOperator: "AND", conditions: [condition] }] };
}
var PLACEHOLDERS = {
  "{{user.id}}": (i) => i.id,
  "{{principal.id}}": (i) => i.id,
  $CURRENT_USER_ID: (i) => i.id,
  "{{user.email}}": (i) => i.email,
  "{{principal.email}}": (i) => i.email,
  $CURRENT_USER_EMAIL: (i) => i.email,
  $CURRENT_USER_TEAMS: (i) => i.teams,
  $CURRENT_USER_ROLES: (i) => i.companyRoles,
  $CURRENT_CUSTOMAPP_USER_ID: (i) => i.appUserId
};
function bindPredicate(p, identity) {
  if (p.rowShare) {
    if (identity.kind !== "USER" || identity.isAppUser || !identity.id) return null;
    return { ...p, rowShare: { keys: shareKeysOf(identity) } };
  }
  let unbound = false;
  const bind = (v) => {
    if (Array.isArray(v)) return v.flatMap((x) => bind(x));
    if (typeof v === "string") {
      const f = PLACEHOLDERS[v.trim()];
      if (f) {
        const value = f(identity);
        if (value === null || value === void 0) unbound = true;
        return value;
      }
      if (v.startsWith("$CURRENT_")) unbound = true;
    }
    return v;
  };
  const whereGroups = p.whereGroups.map((g) => ({ ...g, conditions: (g.conditions ?? []).map((c) => ({ ...c, value: bind(c.value) })) }));
  return unbound ? null : { ...p, whereGroups };
}
function shareKeysOf(identity) {
  return [`U:${identity.id}`, ...identity.teams.map((t) => `T:${t}`), "C:company"];
}
function resolveAccess(identity, policies) {
  const open = { exempt: false, denyAll: false, rows: null, columns: /* @__PURE__ */ new Map(), preImage: [], postImage: [], checked: false };
  if (identity.kind === "OWNER" || identity.kind === "SYSTEM") return { ...open, exempt: true };
  if (identity.kind === "ANONYMOUS") return { ...open, denyAll: true };
  if (!policies.length) return open;
  const access = { ...open, rows: [] };
  if (identity.kind === "USER" && !identity.isAppUser && identity.id) access.writerKey = `U:${identity.id}`;
  let everyRow = false;
  for (const policy of policies) {
    if (policy.rowPredicate === null) {
      everyRow = true;
      continue;
    }
    const bound = bindPredicate(policy.rowPredicate, identity);
    if (bound) access.rows.push(bound);
  }
  if (everyRow) access.rows = null;
  else if (!access.rows.length) access.denyAll = true;
  const rank = (v) => v === void 0 ? 0.5 : ["VISIBLE", "MASKED", "HIDDEN"].indexOf(v);
  for (const policy of policies) {
    for (const rule of policy.columnRules) {
      const prior = access.columns.get(rule.columnName);
      if (!prior) {
        access.columns.set(rule.columnName, { ...rule });
        continue;
      }
      const winner = rank(rule.visibility) < rank(prior.visibility) ? rule : prior;
      access.columns.set(rule.columnName, { ...winner, writable: prior.writable || rule.writable });
    }
  }
  let admitsAll = false;
  for (const policy of policies) {
    const custom = policy.writeCheck === "CUSTOM" && policy.writePredicate !== null;
    const stored = custom ? policy.writePredicate : policy.rowPredicate;
    if (stored === null) {
      admitsAll = true;
      continue;
    }
    if (policy.writeCheck !== "NONE") access.checked = true;
    const bound = bindPredicate(stored, identity);
    if (bound?.rowShare) bound.rowShare = { ...bound.rowShare, write: true };
    if (bound) (policy.writeCheck === "NONE" ? access.preImage : access.postImage).push(bound);
  }
  if (admitsAll) access.checked = false;
  return access;
}
function maskText(text, strategy, hash) {
  if (strategy === "LAST_FOUR") return text.length <= 4 ? REDACTED : `\u2022\u2022\u2022 ${text.slice(-4)}`;
  if (strategy === "HASH") return hash(text);
  return REDACTED;
}
function copyRow(r) {
  return { ...r, values: JSON.parse(JSON.stringify(r.values)) };
}
var Store = class {
  constructor(now, hash) {
    this.now = now;
    this.hash = hash;
  }
  now;
  hash;
  tables = /* @__PURE__ */ new Map();
  /** Row shares (row-sharing tables). */
  shares = [];
  data = /* @__PURE__ */ new Map();
  nextId = 1;
  add(def) {
    this.tables.set(def.logicalId, def);
    this.data.set(def.logicalId, []);
  }
  rows(table) {
    return this.data.get(table.logicalId);
  }
  /** Every table's rows, deep-copied, with the id counter, so a test can go back to this point. */
  dump() {
    const rows = {};
    for (const [k, list] of this.data) rows[k] = list.map(copyRow);
    return { rows, nextId: this.nextId, shares: this.shares.map((x) => ({ ...x })) };
  }
  restore(state) {
    for (const k of this.data.keys()) this.data.set(k, (state.rows[k] ?? []).map(copyRow));
    this.nextId = state.nextId;
    this.shares = (state.shares ?? []).map((x) => ({ ...x }));
  }
  /** A row is in an access predicate's scope: its where-groups match, or (ROW_SHARE) it is shared with the caller. */
  inScope(row, table, p) {
    if (!p.rowShare) return rowMatches(row, table, p);
    const { keys, write } = p.rowShare;
    const groupKey = this.groupKeyOf(table, row);
    return this.shares.some((s) => keys.includes(s.principalKey) && (!write || s.role === "EDITOR") && (s.kind === "ROW" && s.table === table.logicalId && same(s.rowId, row.id) || s.kind === "GROUP" && groupKey !== null && s.group === table.rowShares?.group && s.key === groupKey));
  }
  /** The row's share-group key, or null when the table has no share group or the row has no key. */
  groupKeyOf(table, row) {
    const column = table.rowShares?.group ? table.rowShares.groupColumn : void 0;
    const value = column ? row.values[column] : null;
    return value === null || value === void 0 || value === "" ? null : String(value);
  }
  /**
   * Shares a new row of a row-sharing table with its writer, as the platform does: a new share group is claimed (EDITOR on
   * the group), a row with no group key is shared on its own, and a group that has shares, or rows, is never claimed.
   */
  shareWithWriter(table, row, access) {
    if (!table.rowShares || !access.writerKey) return;
    const key = this.groupKeyOf(table, row);
    if (key === null) {
      this.shares.push({ id: `rs_${this.shares.length + 1}`, kind: "ROW", table: table.logicalId, rowId: row.id, principalKey: access.writerKey, role: "EDITOR" });
      return;
    }
    const group = table.rowShares.group;
    if (this.shares.some((s) => s.kind === "GROUP" && s.group === group && s.key === key)) return;
    if (this.rows(table).some((r) => r !== row && this.groupKeyOf(table, r) === key)) return;
    this.shares.push({ id: `rs_${this.shares.length + 1}`, kind: "GROUP", group, key, principalKey: access.writerKey, role: "EDITOR" });
  }
  /** Builds a row: defaults, types and required columns, as an insert does. */
  build(table, plain) {
    const values = {};
    for (const k of Object.keys(plain)) {
      if (k === "id") continue;
      const col = table.byName.get(k);
      if (!col) throw new DbError(`Column '${k}' not found in schema of ${table.logicalId}.`, "UNKNOWN_COLUMN");
      values[k] = coerce(table, col, plain[k]);
    }
    for (const col of table.columns) {
      if (values[col.name] === void 0) values[col.name] = col.defaultValue === null ? null : coerce(table, col, col.defaultValue);
      if (col.required && values[col.name] === null) throw new DbError(`Column '${col.name}' of ${table.logicalId} is required.`, "REQUIRED_COLUMN");
    }
    const at = this.now();
    const id = typeof plain["id"] === "number" ? plain["id"] : this.nextId;
    this.nextId = Math.max(this.nextId, id) + 1;
    return { id, createdAt: at, updatedAt: at, values };
  }
  /** Test setup: rows go in directly, with no access checks. */
  seed(table, plain) {
    const row = this.build(table, plain);
    this.rows(table).push(row);
    return row;
  }
  scope(table, access) {
    if (access.denyAll) return [];
    const rows = this.rows(table);
    return access.rows === null ? rows : rows.filter((r) => access.rows.some((p) => this.inScope(r, table, p)));
  }
  /** What a row looks like to this identity: hidden columns gone, masked ones transformed. */
  present(table, row, access) {
    const out = {};
    for (const col of table.columns) {
      const value = row.values[col.name];
      const rule = access.columns.get(col.name);
      if (access.exempt || !rule?.visibility && !col.masked || rule?.visibility === "VISIBLE") {
        out[col.name] = toCell(col, value);
        continue;
      }
      if (rule?.visibility === "HIDDEN") continue;
      const cell = { columnType: col.type };
      if (typeof value === "string") cell.textValue = maskText(value, rule ? rule.maskStrategy : "REDACT", this.hash);
      out[col.name] = cell;
    }
    return out;
  }
  wireRow(table, row, access) {
    return { id: row.id, createdAt: row.createdAt, updatedAt: row.updatedAt, columnData: this.present(table, row, access) };
  }
  /** A write response's flat row: column to value, as this identity sees it. */
  flat(table, row, access) {
    const shown = this.present(table, row, access);
    const out = { id: row.id };
    for (const k of Object.keys(shown)) out[k] = cellValue(shown[k]);
    return out;
  }
  readable(table, column, access) {
    if (access.exempt || RESERVED.includes(column)) return;
    const rule = access.columns.get(column);
    const col = table.byName.get(column);
    if (rule ? rule.visibility !== "VISIBLE" : col?.masked) throw new DbError(`You don't have access to column \u201C${column}\u201D.`, "COLUMN_NOT_READABLE");
  }
  writeViolations(columns, access) {
    if (access.exempt) return [];
    const out = [];
    for (const c of columns) {
      const rule = access.columns.get(c);
      if (!rule) continue;
      if (rule.visibility === "HIDDEN") out.push(`Column '${c}' is not accessible`);
      else if (!rule.writable) out.push(`Column '${c}' is read-only for your role`);
    }
    return out;
  }
  query(table, req, access) {
    const predicate = { whereGroups: req.whereGroups ?? [], groupsLogicalOperator: req.groupsLogicalOperator };
    for (const g of predicate.whereGroups) for (const c of g.conditions ?? []) this.readable(table, c.columnName, access);
    const orderBy = req.orderBy ?? [];
    for (const o of orderBy) this.readable(table, o.columnName, access);
    const filtered = this.scope(table, access).filter((r) => rowMatches(r, table, predicate));
    const terms = orderBy.length ? orderBy : [{ columnName: "created_at", direction: "DESC" }, { columnName: "id", direction: "DESC" }];
    const sorted = [...filtered].sort((a, b) => {
      for (const t of terms) {
        const x = reservedValue(a, t.columnName);
        const y = reservedValue(b, t.columnName);
        const dir = String(t.direction ?? "ASC").toUpperCase() === "DESC" ? -1 : 1;
        if (x === null || x === void 0) {
          if (y !== null && y !== void 0) return dir;
          continue;
        }
        if (y === null || y === void 0) return -dir;
        const d = compare(x, y);
        if (d !== 0) return d * dir;
      }
      return 0;
    });
    const requested = req.pageSize === void 0 || req.pageSize === null || req.pageSize === "" ? DEFAULT_PAGE_SIZE : Number(req.pageSize);
    const size = Math.max(1, Math.min(requested, MAX_PAGE_SIZE));
    const cursorMode = req.cursor !== void 0 && req.cursor !== null && req.cursor !== "";
    const start = cursorMode ? Number(req.cursor) : Math.max(0, (Number(req.page ?? 1) - 1) * size);
    const page = sorted.slice(start, start + size);
    const hasMore = start + size < sorted.length;
    const wantTotal = !cursorMode || req.includeTotal === true || req.includeTotal === "true";
    const hidden = new Set(access.exempt ? [] : [...access.columns].filter(([, r]) => r.visibility === "HIDDEN").map(([k]) => k));
    return {
      rows: page.map((r) => this.wireRow(table, r, access)),
      totalCount: wantTotal ? sorted.length : null,
      currentPage: cursorMode ? null : Number(req.page ?? 1),
      totalPages: wantTotal ? Math.ceil(sorted.length / size) : null,
      nextCursor: hasMore ? String(start + size) : null,
      hasMore,
      schema: { columnDefinitions: table.columns.filter((c) => !hidden.has(c.name)).map((c) => ({ columnName: c.name, columnType: c.type, masked: c.masked })) }
    };
  }
  plainValues(table, cells) {
    if (!cells || typeof cells !== "object" || Array.isArray(cells)) throw new DbError(`values for ${table.logicalId} must be an object of column cells.`, "BAD_VALUE");
    const out = {};
    for (const k of Object.keys(cells)) out[k] = cellValue(cells[k]);
    return out;
  }
  insert(table, cells, access) {
    const plain = this.plainValues(table, cells);
    const violations = this.writeViolations(Object.keys(plain), access);
    if (violations.length) throw new DbError(violations.join("; "), "COLUMN_NOT_WRITABLE");
    const before = this.nextId;
    const row = this.build(table, plain);
    const sharesBefore = this.shares.length;
    this.shareWithWriter(table, row, access);
    if (!access.exempt && (access.denyAll || access.rows !== null && !access.rows.some((p) => this.inScope(row, table, p)))) {
      this.nextId = before;
      this.shares.length = sharesBefore;
      throw new DbError(INSERT_OUT_OF_SCOPE, "ROW_OUT_OF_SCOPE");
    }
    this.rows(table).push(row);
    return row;
  }
  update(table, rowId, cells, access) {
    if (table.appendOnly) throw new DbError(APPEND_ONLY_ERROR, "APPEND_ONLY");
    const plain = this.plainValues(table, cells);
    if (!Object.keys(plain).length) throw new DbError(`Update on ${table.logicalId} has no values.`, "BAD_VALUE");
    const violations = this.writeViolations(Object.keys(plain), access);
    if (violations.length) throw new DbError(violations.join("; "), "COLUMN_NOT_WRITABLE");
    const row = this.scope(table, access).find((r) => same(r.id, rowId));
    if (!row) throw new DbError(`Row with ID ${String(rowId)} not found`, "ROW_NOT_FOUND");
    const values = { ...row.values };
    for (const k of Object.keys(plain)) {
      const col = table.byName.get(k);
      if (!col) throw new DbError(`Column '${k}' not found in schema of ${table.logicalId}.`, "UNKNOWN_COLUMN");
      values[k] = coerce(table, col, plain[k]);
      if (col.required && values[k] === null) throw new DbError(`Column '${k}' of ${table.logicalId} is required.`, "REQUIRED_COLUMN");
    }
    const next = { ...row, values, updatedAt: this.now() };
    if (!access.exempt && access.checked) {
      const ok = access.preImage.some((p) => this.inScope(row, table, p)) || access.postImage.some((p) => this.inScope(next, table, p));
      if (!ok) throw new DbError(UPDATE_OUT_OF_SCOPE, "ROW_OUT_OF_SCOPE");
    }
    const oldRow = { ...row };
    Object.assign(row, next);
    return { oldRow, newRow: row };
  }
  delete(table, predicate, access) {
    if (table.appendOnly) throw new DbError(APPEND_ONLY_ERROR, "APPEND_ONLY");
    const gone = this.scope(table, access).filter((r) => rowMatches(r, table, predicate));
    const ids = new Set(gone.map((r) => r.id));
    this.data.set(table.logicalId, this.rows(table).filter((r) => !ids.has(r.id)));
    return gone;
  }
};

// src/harness/core/prelude.ts
init_cjs_shims();
var PRELUDE = String.raw`(function (bridge, configJson) {
  'use strict';
  var parse = JSON.parse, stringify = JSON.stringify, S = String, Err = Error, RealDate = Date;
  var config = parse(configJson);
  var g = globalThis;

  function call(op, args) {
    var r = parse(bridge(op, stringify(args === undefined ? null : args)));
    if (r.thrown) {
      var E = g[r.thrown.name] || Err;
      throw new E(r.thrown.message);
    }
    return r.value;
  }
  function define(name, value) {
    Object.defineProperty(g, name, { value: value, writable: true, configurable: true, enumerable: false });
  }
  var frozen = Object.freeze;
  function text(args) {
    var out = [];
    for (var i = 0; i < args.length; i++) out.push(S(args[i]));
    return out.join(' ');
  }
  function orNull(v) { return v === undefined ? null : v; }

  // Globals a browser or Node has and the platform's engine does not.
  ['WebAssembly', 'setTimeout', 'setInterval', 'clearTimeout', 'clearInterval', 'setImmediate', 'clearImmediate',
   'queueMicrotask', 'fetch', 'XMLHttpRequest', 'require', 'module', 'process', 'global', 'Buffer', 'window',
   'document'].forEach(function (k) {
    try { delete g[k]; } catch (e) { /* not there */ }
  });

  // A fake clock and a repeatable Math.random.
  var FakeDate = (function () {
    function D() {
      if (!new.target) return new RealDate(call('clock.now')).toString();
      if (arguments.length === 0) return Reflect.construct(RealDate, [call('clock.now')], new.target);
      return Reflect.construct(RealDate, Array.prototype.slice.call(arguments), new.target);
    }
    Object.setPrototypeOf(D, RealDate);
    D.prototype = RealDate.prototype;
    D.now = function () { return call('clock.now'); };
    return D;
  })();
  Object.defineProperty(RealDate.prototype, 'constructor', { value: FakeDate, writable: true, configurable: true });
  define('Date', FakeDate);
  var seed = config.seed >>> 0;
  Math.random = function () {
    seed = (seed + 0x6D2B79F5) >>> 0;
    var t = seed;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };

  function log(level) { return function () { call('console', [level, text(arguments)]); }; }
  define('console', frozen({ log: log('LOG'), info: log('INFO'), warn: log('WARN'), error: log('ERROR'), debug: log('DEBUG') }));
  define('print', function () { call('print', text(arguments)); });

  var finalResponse = null;
  function serialize(v) {
    if (v === null || v === undefined) return null;
    if (typeof v === 'string') return v;
    if (typeof v === 'object') { try { return stringify(v); } catch (e) { return S(v); } }
    return S(v);
  }
  define('response', frozen({
    setResponse: function (v) { finalResponse = serialize(v); call('response', finalResponse); },
    getFinalResponse: function () { return finalResponse; }
  }));

  var vars = config.variables;
  var own = Object.prototype.hasOwnProperty;
  define('variables', frozen({
    get: function (k) { return own.call(vars, k) ? vars[k] : null; },
    has: function (k) { return own.call(vars, k); },
    keys: function () { return Object.keys(vars); },
    size: function () { return Object.keys(vars).length; }
  }));

  define('tools', frozen({
    invokeById: function (id, json) { return call('tools.invokeById', [orNull(id), orNull(json)]); },
    invokeAll: function (json) { return call('tools.invokeAll', orNull(json)); },
    lastInvocationId: function () { return call('tools.lastInvocationId'); }
  }));
  define('agents', frozen({
    invoke: function (id, message, images, promptVariables) { return call('agents.invoke', [orNull(id), orNull(message), orNull(images), orNull(promptVariables)]); },
    invokeAll: function (json) { return call('agents.invokeAll', orNull(json)); }
  }));
  define('llm', frozen({
    invoke: function (system, user, maxTokens) { return call('llm.invoke', [orNull(system), orNull(user), orNull(maxTokens)]); }
  }));
  function http(method) {
    return function (request, body) { return call('api', [method.toUpperCase(), orNull(request), orNull(body)]); };
  }
  define('api', frozen({ get: http('get'), post: http('post'), put: http('put'), patch: http('patch'), delete: http('delete') }));
  define('secrets', frozen({
    ref: function (name, opts) { return call('secrets.ref', [orNull(name), orNull(opts)]); },
    verifyHmacSha256: function (name, message, signature) { return call('secrets.verifyHmac', [orNull(name), orNull(message), orNull(signature), { encoding: 'HEX' }]); },
    verifyHmac: function (name, message, signature, opts) { return call('secrets.verifyHmac', [orNull(name), orNull(message), orNull(signature), orNull(opts)]); },
    hmac: function (name, message, opts) { return call('secrets.hmac', [orNull(name), orNull(message), orNull(opts)]); },
    signJwtHs256: function (name, a, b) { return call('secrets.signJwt', b === undefined ? [orNull(name), null, orNull(a)] : [orNull(name), orNull(a), b]); }
  }));
  define('cryptoUtils', frozen({
    hmac: function (key, message, algorithm, encoding) { return call('crypto.hmac', [key, message, algorithm === undefined ? 'SHA256' : algorithm, encoding === undefined ? 'HEX' : encoding]); },
    sha256Hex: function (m) { return call('crypto.hash', [m, 'HEX']); },
    sha256Base64: function (m) { return call('crypto.hash', [m, 'BASE64']); },
    sha256: function (m, encoding) { return call('crypto.hash', [m, encoding === undefined ? 'HEX' : encoding]); },
    // Constant time in the host; null or undefined on either side is false, as on the platform.
    timingSafeEqual: function (a, b) { return call('crypto.timingSafeEqual', [a === undefined ? null : a, b === undefined ? null : b]); },
    // Secure randomness (the platform's SecureRandom; here the host's). Not seeded: unlike Math.random, never repeatable.
    randomToken: function (length, alphabet) { return call('crypto.randomToken', [orNull(length), orNull(alphabet)]); },
    randomBytes: function (n, encoding) { return call('crypto.randomBytes', [orNull(n), orNull(encoding)]); },
    randomUUID: function () { return call('crypto.randomUUID', []); }
  }));
  function num(v) {
    var n = Number(v);
    if (typeof v === 'string' && (v.trim() === '' || Number.isNaN(n))) throw new Err('For input string: "' + v + '"');
    return n;
  }
  define('mathUtils', frozen({
    add: function (a, b) { return num(a) + num(b); },
    subtract: function (a, b) { return a - b; },
    multiply: function (a, b) { return a * b; },
    divide: function (a, b) { if (b === 0) throw new Err('Division by zero'); return a / b; },
    power: function (a, b) { return Math.pow(a, b); },
    sqrt: function (a) { if (a < 0) throw new Err('Cannot calculate square root of negative number'); return Math.sqrt(a); },
    random: function () { return Math.random(); },
    randomBetween: function (min, max) { return min + Math.random() * (max - min); }
  }));
  define('waitUtils', frozen({ sleep: function (ms) { call('wait', ms); } }));
  function helper(name) {
    return new Proxy({}, { get: function (t, m) {
      if (typeof m !== 'string') return undefined;
      return function () { return call('helper', [name, m, Array.prototype.slice.call(arguments)]); };
    } });
  }
  ['connector', 'bank', 'payments', 'db', 'queues', 'vault', 'computePlan', 'metrics', 'telehealth', 'notify', 'files', 'buckets'].forEach(function (k) { define(k, helper(k)); });

  // autessa.<namespace>.<method>(body, opts): every call returns the {ok, data, errors} envelope.
  function sdk(path) {
    function f(body, opts) { return call('sdk', [path.join('.'), body === undefined ? {} : body, orNull(opts)]); }
    return new Proxy(f, { get: function (t, m) {
      if (typeof m !== 'string') return undefined;
      return sdk(path.concat([m]));
    } });
  }
  define('autessa', sdk([]));
})`;
function wrapScript(source) {
  return `try {
    ${source}
} catch (error) {
    if (error.stack) {
        console.error(error.stack);
    } else {
        console.error(error.name + ':', error.message);
    }
    throw error;
}
`;
}

// src/harness/core/sdk-names.ts
init_cjs_shims();

// src/harness/core/sdk-methods.json
var sdk_methods_default = {
  about: "GENERATED by scripts/sync-autessascript-sdk.mjs. Every autessa.* method an AutessaScript tool can call at runtime (the scriptable endpoints of the source manifest, camelCased like the runtime does). Do not edit by hand.",
  source: {
    name: "Autessa platform AutessaScript SDK manifest",
    date: "2026-12-25"
  },
  count: 727,
  methods: [
    "agentFirewall.approveChallenge",
    "agentFirewall.challenge",
    "agentFirewall.clearSession",
    "agentFirewall.createPassphrase",
    "agentFirewall.decide",
    "agentFirewall.deletePassphrase",
    "agentFirewall.deletePolicy",
    "agentFirewall.deleteTool",
    "agentFirewall.denyChallenge",
    "agentFirewall.events",
    "agentFirewall.getPolicy",
    "agentFirewall.inspect",
    "agentFirewall.listPolicies",
    "agentFirewall.listTools",
    "agentFirewall.passphrases",
    "agentFirewall.putPolicy",
    "agentFirewall.putTool",
    "agentFirewall.rotateWordOfDay",
    "agentFirewall.rulesPreview",
    "agentFirewall.simulationsStart",
    "agentFirewall.totpConfirm",
    "agentFirewall.totpEnroll",
    "agentFirewall.totpRemove",
    "agentFirewall.totpResetSubject",
    "agentFirewall.totpStatus",
    "agentFirewall.updatePassphrase",
    "agentFirewall.voiceGenerateAudioUploadLink",
    "agentFirewall.voiceScore",
    "agentFirewall.wordOfDay",
    "agents.all",
    "agents.conversations.conversation",
    "agents.conversations.history",
    "agents.create",
    "agents.delete",
    "agents.execute",
    "agents.executeClose",
    "agents.executeCreate",
    "agents.generateAudioUploadLink",
    "agents.generateFileUploadLink",
    "agents.generateImageUploadLink",
    "agents.get",
    "agents.getSharingDetails",
    "agents.publish",
    "agents.rollback",
    "agents.share",
    "agents.statistics",
    "agents.submitEvaluation",
    "agents.update",
    "agents.versions",
    "app.accessTokens.create",
    "app.accessTokens.getLink",
    "app.accessTokens.list",
    "app.accessTokens.restore",
    "app.accessTokens.revoke",
    "app.accessTokens.rotate",
    "app.all",
    "app.checkSlug",
    "app.clone",
    "app.create",
    "app.delete",
    "app.domains.add",
    "app.domains.remove",
    "app.domains.status",
    "app.domains.verify",
    "app.get",
    "app.getAppInfo",
    "app.getSharingDetails",
    "app.notifications.send",
    "app.publish",
    "app.publishStatus",
    "app.rollback",
    "app.share",
    "app.update",
    "app.versions",
    "app.visibleUrls",
    "autessadb.accessLog.list",
    "autessadb.analytics.addColumns",
    "autessadb.analytics.appendRows",
    "autessadb.analytics.archive.deleteArchived",
    "autessadb.analytics.archive.restore",
    "autessadb.analytics.archive.segments",
    "autessadb.analytics.ask",
    "autessadb.analytics.backend.get",
    "autessadb.analytics.backend.set",
    "autessadb.analytics.cancel",
    "autessadb.analytics.create",
    "autessadb.analytics.createAgentTools",
    "autessadb.analytics.deleteRows",
    "autessadb.analytics.derive",
    "autessadb.analytics.describe",
    "autessadb.analytics.estimate",
    "autessadb.analytics.inferSchema",
    "autessadb.analytics.jobDownloadUrl",
    "autessadb.analytics.jobResults",
    "autessadb.analytics.jobStatus",
    "autessadb.analytics.jobs",
    "autessadb.analytics.load",
    "autessadb.analytics.loadFromS3",
    "autessadb.analytics.loadFromTable",
    "autessadb.analytics.loadFromUrl",
    "autessadb.analytics.preview",
    "autessadb.analytics.query",
    "autessadb.analytics.setLifecycle",
    "autessadb.analytics.setRetention",
    "autessadb.analytics.sources.add",
    "autessadb.analytics.sources.delete",
    "autessadb.analytics.sources.list",
    "autessadb.analytics.sources.setup",
    "autessadb.analytics.suggestSemantics",
    "autessadb.analytics.updatePartitioning",
    "autessadb.analytics.updateSemantics",
    "autessadb.analytics.uploads.abort",
    "autessadb.analytics.uploads.complete",
    "autessadb.analytics.uploads.create",
    "autessadb.analytics.uploads.partUrls",
    "autessadb.analytics.uploads.progress",
    "autessadb.analytics.uploads.resume",
    "autessadb.analytics.uploads.start",
    "autessadb.drive.access",
    "autessadb.drive.buildFile",
    "autessadb.drive.buildStatus",
    "autessadb.drive.comments.add",
    "autessadb.drive.comments.delete",
    "autessadb.drive.comments.edit",
    "autessadb.drive.comments.list",
    "autessadb.drive.comments.resolve",
    "autessadb.drive.create",
    "autessadb.drive.downloadUrl",
    "autessadb.drive.edit",
    "autessadb.drive.emptyTrash",
    "autessadb.drive.fetch",
    "autessadb.drive.find",
    "autessadb.drive.grep",
    "autessadb.drive.links.create",
    "autessadb.drive.links.list",
    "autessadb.drive.links.open",
    "autessadb.drive.links.revoke",
    "autessadb.drive.ls",
    "autessadb.drive.mkdir",
    "autessadb.drive.move",
    "autessadb.drive.pull",
    "autessadb.drive.purge",
    "autessadb.drive.push",
    "autessadb.drive.read",
    "autessadb.drive.rename",
    "autessadb.drive.restore",
    "autessadb.drive.search",
    "autessadb.drive.settingsGet",
    "autessadb.drive.settingsUpdate",
    "autessadb.drive.shares.list",
    "autessadb.drive.shares.remove",
    "autessadb.drive.shares.sharedWithCompany",
    "autessadb.drive.shares.sharedWithMe",
    "autessadb.drive.shares.upsert",
    "autessadb.drive.stat",
    "autessadb.drive.status",
    "autessadb.drive.transferOwner",
    "autessadb.drive.trash",
    "autessadb.drive.trashList",
    "autessadb.drive.tree",
    "autessadb.drive.upload",
    "autessadb.drive.uploads.abort",
    "autessadb.drive.uploads.append",
    "autessadb.drive.uploads.commit",
    "autessadb.drive.uploads.completeMultipart",
    "autessadb.drive.uploads.create",
    "autessadb.drive.uploads.partUrls",
    "autessadb.drive.uploads.progress",
    "autessadb.drive.uploads.resume",
    "autessadb.drive.usage",
    "autessadb.drive.versions.list",
    "autessadb.drive.versions.restore",
    "autessadb.drive.write",
    "autessadb.query.aggregate",
    "autessadb.query.batchDelete",
    "autessadb.query.batchUpdate",
    "autessadb.query.bulkDeleteByIds",
    "autessadb.query.bulkInsert",
    "autessadb.query.bulkUpdateByIds",
    "autessadb.query.changeHistory",
    "autessadb.query.changeHistoryCheck",
    "autessadb.query.changeMatching",
    "autessadb.query.changeMatchingCancel",
    "autessadb.query.changeMatchingProgress",
    "autessadb.query.chooseContentOffer",
    "autessadb.query.contentOffers",
    "autessadb.query.deleteRow",
    "autessadb.query.generateUploadLink",
    "autessadb.query.getData",
    "autessadb.query.getSingleRow",
    "autessadb.query.insert",
    "autessadb.query.joinQuery",
    "autessadb.query.query",
    "autessadb.query.semanticSearch",
    "autessadb.query.update",
    "autessadb.roles.create",
    "autessadb.roles.delete",
    "autessadb.roles.get",
    "autessadb.roles.list",
    "autessadb.roles.update",
    "autessadb.shares.list",
    "autessadb.shares.share",
    "autessadb.shares.unshare",
    "autessadb.tables.all",
    "autessadb.tables.cliDelete",
    "autessadb.tables.create",
    "autessadb.tables.get",
    "autessadb.tables.getSharingDetails",
    "autessadb.tables.listDeleted",
    "autessadb.tables.restore",
    "autessadb.tables.share",
    "autessadb.tables.updateSchema",
    "autessadb.tables.updateSettings",
    "autessadb.trigger.add",
    "autessadb.trigger.all",
    "autessadb.trigger.delete",
    "autessadb.trigger.disable",
    "autessadb.trigger.enable",
    "autessadb.trigger.get",
    "autessadb.trigger.history",
    "autessadb.trigger.update",
    "autodocs.createAgent",
    "autodocs.createWorkflow",
    "autodocs.delete",
    "autodocs.generate",
    "autodocs.get",
    "autodocs.list",
    "autodocs.publish",
    "autodocs.save",
    "billing.account",
    "billing.address",
    "billing.billExplained",
    "billing.budget",
    "billing.invoicePreview",
    "billing.invoices",
    "billing.paymentConfig",
    "billing.plan",
    "billing.setAddress",
    "billing.sources",
    "billing.task",
    "billing.tasks",
    "billing.usageSummary",
    "browserLogins.delete",
    "browserLogins.list",
    "browserWorkflows.delete",
    "browserWorkflows.list",
    "browserWorkflows.run",
    "browserWorkflows.runStatus",
    "browserWorkflows.steps",
    "company.create",
    "company.invite",
    "company.members",
    "company.removeMember",
    "company.roles",
    "company.setMemberRoles",
    "company.speechVocabularyGet",
    "company.speechVocabularyUpdate",
    "company.teams.addLead",
    "company.teams.addMember",
    "company.teams.create",
    "company.teams.delete",
    "company.teams.list",
    "company.teams.members",
    "company.teams.removeLead",
    "company.teams.removeMember",
    "company.teams.update",
    "company.update",
    "company.usageStatus",
    "connectors.acumatica.all",
    "connectors.acumatica.apiVersions",
    "connectors.acumatica.delete",
    "connectors.acumatica.get",
    "connectors.acumatica.getSharingDetails",
    "connectors.acumatica.share",
    "connectors.acumatica.update",
    "connectors.beehiiv.all",
    "connectors.beehiiv.create",
    "connectors.beehiiv.delete",
    "connectors.beehiiv.get",
    "connectors.beehiiv.testConnection",
    "connectors.beehiiv.update",
    "connectors.bluesky.all",
    "connectors.bluesky.delete",
    "connectors.bluesky.get",
    "connectors.bluesky.getSharingDetails",
    "connectors.bluesky.share",
    "connectors.bluesky.update",
    "connectors.box.all",
    "connectors.box.delete",
    "connectors.box.get",
    "connectors.box.getSharingDetails",
    "connectors.box.share",
    "connectors.box.syncFolders",
    "connectors.box.update",
    "connectors.box.updateAvailableFolders",
    "connectors.box.viewAvailableFolders",
    "connectors.facebook.all",
    "connectors.facebook.delete",
    "connectors.facebook.get",
    "connectors.facebook.getSharingDetails",
    "connectors.facebook.share",
    "connectors.facebook.update",
    "connectors.ghost.all",
    "connectors.ghost.delete",
    "connectors.ghost.get",
    "connectors.ghost.getSharingDetails",
    "connectors.ghost.share",
    "connectors.ghost.testConnection",
    "connectors.ghost.update",
    "connectors.gmail.all",
    "connectors.gmail.delete",
    "connectors.gmail.get",
    "connectors.gmail.getSharingDetails",
    "connectors.gmail.share",
    "connectors.gmail.update",
    "connectors.gmail.updateAvailableLabels",
    "connectors.gmail.viewAvailableLabels",
    "connectors.googleAnalytics.all",
    "connectors.googleAnalytics.bigqueryDatasets",
    "connectors.googleAnalytics.bigqueryProjects",
    "connectors.googleAnalytics.bigqueryTables",
    "connectors.googleAnalytics.delete",
    "connectors.googleAnalytics.get",
    "connectors.googleAnalytics.share",
    "connectors.googleAnalytics.update",
    "connectors.googleCalendar.all",
    "connectors.googleCalendar.delete",
    "connectors.googleCalendar.get",
    "connectors.googleCalendar.getSharingDetails",
    "connectors.googleCalendar.share",
    "connectors.googleCalendar.syncCalendars",
    "connectors.googleCalendar.update",
    "connectors.googleCalendar.updateAvailableCalendars",
    "connectors.googleCalendar.viewAvailableCalendars",
    "connectors.instagram.all",
    "connectors.instagram.delete",
    "connectors.instagram.get",
    "connectors.instagram.getSharingDetails",
    "connectors.instagram.share",
    "connectors.instagram.update",
    "connectors.linkedin.all",
    "connectors.linkedin.delete",
    "connectors.linkedin.get",
    "connectors.linkedin.getSharingDetails",
    "connectors.linkedin.share",
    "connectors.linkedin.update",
    "connectors.mailchimp.all",
    "connectors.mailchimp.delete",
    "connectors.mailchimp.get",
    "connectors.mailchimp.getSharingDetails",
    "connectors.mailchimp.share",
    "connectors.mailchimp.update",
    "connectors.notion.all",
    "connectors.notion.delete",
    "connectors.notion.get",
    "connectors.notion.getSharingDetails",
    "connectors.notion.lookupDatabaseSchema",
    "connectors.notion.lookupDatabases",
    "connectors.notion.lookupPages",
    "connectors.notion.share",
    "connectors.notion.update",
    "connectors.outlook.all",
    "connectors.outlook.delete",
    "connectors.outlook.get",
    "connectors.outlook.getSharingDetails",
    "connectors.outlook.listFolders",
    "connectors.outlook.share",
    "connectors.outlook.update",
    "connectors.outlookCalendar.all",
    "connectors.outlookCalendar.delete",
    "connectors.outlookCalendar.get",
    "connectors.outlookCalendar.getSharingDetails",
    "connectors.outlookCalendar.listCalendars",
    "connectors.outlookCalendar.share",
    "connectors.outlookCalendar.update",
    "connectors.quickbooks.all",
    "connectors.quickbooks.delete",
    "connectors.quickbooks.get",
    "connectors.quickbooks.getSharingDetails",
    "connectors.quickbooks.revokeAccess",
    "connectors.quickbooks.share",
    "connectors.quickbooks.update",
    "connectors.slack.all",
    "connectors.slack.bots.all",
    "connectors.slack.bots.create",
    "connectors.slack.bots.delete",
    "connectors.slack.bots.get",
    "connectors.slack.bots.targets",
    "connectors.slack.bots.update",
    "connectors.slack.delete",
    "connectors.slack.get",
    "connectors.slack.getSharingDetails",
    "connectors.slack.share",
    "connectors.slack.update",
    "connectors.threads.all",
    "connectors.threads.delete",
    "connectors.threads.get",
    "connectors.threads.getSharingDetails",
    "connectors.threads.share",
    "connectors.threads.update",
    "connectors.tiktok.all",
    "connectors.tiktok.delete",
    "connectors.tiktok.get",
    "connectors.tiktok.update",
    "connectors.twitter.all",
    "connectors.twitter.delete",
    "connectors.twitter.get",
    "connectors.twitter.getSharingDetails",
    "connectors.twitter.share",
    "connectors.twitter.update",
    "connectors.youtube.all",
    "connectors.youtube.delete",
    "connectors.youtube.get",
    "connectors.youtube.update",
    "connectors.zohocrm.all",
    "connectors.zohocrm.delete",
    "connectors.zohocrm.get",
    "connectors.zohocrm.getSharingDetails",
    "connectors.zohocrm.share",
    "connectors.zohocrm.update",
    "conversationSync.all",
    "conversationSync.create",
    "conversationSync.delete",
    "conversationSync.get",
    "conversationSync.update",
    "customWebhooks.create",
    "customWebhooks.delete",
    "customWebhooks.get",
    "customWebhooks.getAll",
    "customWebhooks.getExecutionHistory",
    "customWebhooks.refreshApiKey",
    "customWebhooks.replay",
    "customWebhooks.test",
    "customWebhooks.update",
    "eSignature.companyMembers",
    "eSignature.contacts",
    "eSignature.envelopeDirectLinks",
    "eSignature.envelopeDownload",
    "eSignature.envelopeGet",
    "eSignature.envelopeList",
    "eSignature.envelopeView",
    "eSignature.folderAddEnvelopes",
    "eSignature.folderCreate",
    "eSignature.folderGet",
    "eSignature.folderList",
    "eSignature.folderRemoveEnvelopes",
    "eSignature.inboxList",
    "eSignature.templateGet",
    "eSignature.templateList",
    "evaluations.grade",
    "evaluations.itemsGet",
    "evaluations.jobsCreate",
    "evaluations.jobsGet",
    "evaluations.jobsItems",
    "evaluations.jobsList",
    "evidence.delete",
    "evidence.get",
    "evidence.list",
    "evidence.seal",
    "evidence.verify",
    "managers.conversation",
    "managers.conversations",
    "managers.create",
    "managers.delete",
    "managers.generateAudioUploadLink",
    "managers.generateFileUploadLink",
    "managers.generateImageUploadLink",
    "managers.get",
    "managers.getAll",
    "managers.getSharingDetails",
    "managers.publish",
    "managers.rollback",
    "managers.share",
    "managers.statistics",
    "managers.submitEvaluation",
    "managers.update",
    "managers.versions",
    "marketplace.checkUpgrade",
    "marketplace.createTemplateFromManifest",
    "marketplace.createVersion",
    "marketplace.getManifest",
    "marketplace.getTemplate",
    "marketplace.listCategories",
    "marketplace.listFeatured",
    "marketplace.listInstallations",
    "marketplace.listMyTemplates",
    "marketplace.listTemplates",
    "marketplace.publishOptions",
    "marketplace.publishToCompany",
    "marketplace.submitForReview",
    "marketplace.updateTemplate",
    "marketplace.upgradeInstallation",
    "marketplace.upgradeStatus",
    "marketplace.uploadListingImage",
    "mcp.serverCreate",
    "mcp.serverDelete",
    "mcp.serverGet",
    "mcp.serverListPrompts",
    "mcp.serverListResources",
    "mcp.serverListTools",
    "mcp.serverTestConnection",
    "mcp.serverUpdate",
    "mcp.serversList",
    "meetings.botsGet",
    "meetings.botsHealth",
    "meetings.botsInboundActivity",
    "meetings.botsList",
    "meetings.botsNameAvailable",
    "meetings.botsPermissions",
    "meetings.botsSharePreview",
    "meetings.botsUpcomingMeetings",
    "meetings.recordingsGet",
    "meetings.recordingsList",
    "models.catalog",
    "models.disable",
    "models.enable",
    "models.enabled",
    "models.infer",
    "models.job",
    "payments.agentCards.addFunds",
    "payments.agentCards.archiveVendor",
    "payments.agentCards.cancelRequest",
    "payments.agentCards.closeCard",
    "payments.agentCards.decideRequest",
    "payments.agentCards.freezeCard",
    "payments.agentCards.getAccount",
    "payments.agentCards.getRequest",
    "payments.agentCards.getRules",
    "payments.agentCards.listCards",
    "payments.agentCards.listRequests",
    "payments.agentCards.listTransactions",
    "payments.agentCards.listVendors",
    "payments.agentCards.saveCard",
    "payments.agentCards.saveRules",
    "payments.agentCards.setAutoTopup",
    "payments.agentCards.withdraw",
    "payments.archiveCustomer",
    "payments.archivePlan",
    "payments.cancelSubscription",
    "payments.cancelSubscriptionAtPeriodEnd",
    "payments.changeSubscriptionPlan",
    "payments.completeTaxSetup",
    "payments.createCustomer",
    "payments.createInvoice",
    "payments.createInvoiceTemplate",
    "payments.createLogoUpload",
    "payments.createPlan",
    "payments.createRecurringInvoice",
    "payments.createTaxRegistration",
    "payments.deleteInvoiceTemplate",
    "payments.endRecurringInvoice",
    "payments.getAccount",
    "payments.getCustomer",
    "payments.getInvoice",
    "payments.getInvoiceLink",
    "payments.getInvoiceTemplate",
    "payments.getPlan",
    "payments.getRecurringInvoice",
    "payments.getSetupStatus",
    "payments.getStatus",
    "payments.getSubscription",
    "payments.getTaxSuggestion",
    "payments.getTaxSummary",
    "payments.listBankAccounts",
    "payments.listCustomers",
    "payments.listInvoiceTemplates",
    "payments.listInvoices",
    "payments.listPlans",
    "payments.listRecurringInvoices",
    "payments.listSubscriptions",
    "payments.listTaxRegistrations",
    "payments.listTransactions",
    "payments.pauseRecurringInvoice",
    "payments.previewInvoice",
    "payments.previewRecurringInvoice",
    "payments.previewSubscriptionPlanChange",
    "payments.recordInvoicePayment",
    "payments.resendInvoice",
    "payments.resumeRecurringInvoice",
    "payments.resumeSubscription",
    "payments.searchCustomers",
    "payments.sendInvoice",
    "payments.sendSubscriptionLink",
    "payments.setInvoiceReminders",
    "payments.setPayoutSchedule",
    "payments.startInvoicePayment",
    "payments.startSetup",
    "payments.updateBranding",
    "payments.updateBusinessProfile",
    "payments.updateCustomer",
    "payments.updateInvoice",
    "payments.updateInvoiceTemplate",
    "payments.updatePlan",
    "payments.updateRecurringInvoice",
    "payments.voidInvoice",
    "phoneNumbers.audioUploadLink",
    "phoneNumbers.callGet",
    "phoneNumbers.callListen",
    "phoneNumbers.callsList",
    "phoneNumbers.configGet",
    "phoneNumbers.configsList",
    "phoneNumbers.configureRouting",
    "phoneNumbers.hostedList",
    "phoneNumbers.hostedStatus",
    "phoneNumbers.placeCall",
    "phoneNumbers.purchaseNumber",
    "phoneNumbers.searchNumbers",
    "phoneNumbers.setAutomation",
    "phoneNumbers.smsAttachNumber",
    "phoneNumbers.smsDetachNumber",
    "phoneNumbers.smsMessagesList",
    "phoneNumbers.smsRegistrationGet",
    "phoneNumbers.smsSend",
    "phoneNumbers.smsThreadGet",
    "phoneNumbers.smsThreadsList",
    "phoneNumbers.updateCallFlow",
    "phoneNumbers.updateCallSettings",
    "phoneNumbers.updateTextFlow",
    "phoneNumbers.voiceOptions",
    "phoneReminders.create",
    "phoneReminders.delete",
    "phoneReminders.get",
    "phoneReminders.list",
    "phoneReminders.scanNow",
    "phoneReminders.updateCalendars",
    "phoneReminders.updateSettings",
    "qrCodes.create",
    "qrCodes.delete",
    "qrCodes.get",
    "qrCodes.list",
    "qrCodes.setShareLevel",
    "qrCodes.share",
    "qrCodes.shares",
    "qrCodes.stats",
    "qrCodes.unshare",
    "qrCodes.update",
    "resourceBundles.exportBundle",
    "resourceBundles.listAppVersions",
    "resourceBundles.listSelectable",
    "resourceBundles.previewExport",
    "sandbox.policiesCreate",
    "sandbox.policiesDelete",
    "sandbox.policiesList",
    "sandbox.policiesUpdate",
    "sandbox.runsCaseGet",
    "sandbox.runsDelete",
    "sandbox.runsGet",
    "sandbox.runsList",
    "sandbox.runsStart",
    "sandbox.testSetsCreate",
    "sandbox.testSetsDelete",
    "sandbox.testSetsGet",
    "sandbox.testSetsList",
    "sandbox.testSetsUpdate",
    "scheduledEvents.all",
    "scheduledEvents.create",
    "scheduledEvents.delete",
    "scheduledEvents.get",
    "scheduledEvents.getSharingDetails",
    "scheduledEvents.history",
    "scheduledEvents.share",
    "scheduledEvents.toggle",
    "scheduledEvents.update",
    "secrets.allowResource",
    "secrets.audit",
    "secrets.create",
    "secrets.delete",
    "secrets.get",
    "secrets.list",
    "secrets.revealApprove",
    "secrets.revealCancel",
    "secrets.revealDeny",
    "secrets.revealRequest",
    "secrets.revealRequests",
    "secrets.rotate",
    "secrets.seal",
    "secrets.update",
    "sharing.apply",
    "sharing.bulkGet",
    "sharing.companyReport",
    "sharing.get",
    "sharing.plan",
    "sharing.searchPrincipals",
    "syntheticData.append",
    "syntheticData.approve",
    "syntheticData.cancel",
    "syntheticData.create",
    "syntheticData.discard",
    "syntheticData.excludeRows",
    "syntheticData.export",
    "syntheticData.generate",
    "syntheticData.get",
    "syntheticData.list",
    "syntheticData.preview",
    "syntheticData.proposeSchema",
    "syntheticData.regenerateBatch",
    "tools.all",
    "tools.create",
    "tools.createFromMcp",
    "tools.delete",
    "tools.execute",
    "tools.get",
    "tools.getSharingDetails",
    "tools.history.detail",
    "tools.history.list",
    "tools.publish",
    "tools.rollback",
    "tools.share",
    "tools.update",
    "tools.versions",
    "triggerHistory.detail",
    "triggerHistory.list",
    "user.role",
    "voice.voiceModelsList",
    "voice.voicesList",
    "workqueues.cancelGroup",
    "workqueues.create",
    "workqueues.enqueue",
    "workqueues.get",
    "workqueues.itemsGet",
    "workqueues.itemsList",
    "workqueues.list",
    "workqueues.pause",
    "workqueues.progress",
    "workqueues.resume",
    "workqueues.retryDead",
    "workqueues.update"
  ]
};

// src/harness/core/sdk-names.ts
var SDK_METHODS = new Set(sdk_methods_default.methods);
var BRANCHES = new Set(
  sdk_methods_default.methods.flatMap((m) => {
    const parts = m.split(".");
    return parts.slice(1).map((_, i) => parts.slice(0, i + 1).join("."));
  })
);
var SDK_SOURCE = sdk_methods_default.source;
function isSdkMethod(path) {
  return SDK_METHODS.has(path);
}
function isSdkBranch(path) {
  return BRANCHES.has(path);
}
function editDistance(a, b) {
  const prev = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    let diag = prev[0];
    prev[0] = i;
    for (let j = 1; j <= b.length; j++) {
      const up = prev[j];
      prev[j] = Math.min(up + 1, prev[j - 1] + 1, diag + (a[i - 1] === b[j - 1] ? 0 : 1));
      diag = up;
    }
  }
  return prev[b.length];
}
var words = (s) => s.replace(/([a-z0-9])([A-Z])/g, "$1 $2").toLowerCase().split(/[^a-z0-9]+/).filter(Boolean).map((w) => w.replace(/s$/, ""));
function segmentScore(a, b) {
  const x = a.toLowerCase();
  const y = b.toLowerCase();
  if (x === y) return 3;
  if (x.length >= 3 && y.includes(x) || y.length >= 3 && x.includes(y)) return 2;
  if (editDistance(x, y) <= Math.max(1, Math.floor(Math.min(x.length, y.length) / 4))) return 2;
  const wa = words(a);
  return words(b).some((w) => wa.includes(w)) ? 1 : 0;
}
function overlap(want, have) {
  const free = [...have];
  let total = 0;
  for (const w of want) {
    let best = -1;
    let at = -1;
    free.forEach((h, i) => {
      const s = segmentScore(w, h);
      if (s > best) [best, at] = [s, i];
    });
    if (best > 0) {
      total += best;
      free.splice(at, 1);
    }
  }
  return total;
}
function suggestSdkMethod(path) {
  const parts = path.split(".").filter(Boolean);
  if (!parts.length) return null;
  const method = parts[parts.length - 1];
  const prefix = parts.slice(0, -1);
  let best = null;
  for (const name of SDK_METHODS) {
    const cand = name.split(".");
    const m = cand[cand.length - 1];
    const methodScore = m === method ? 6 : m.toLowerCase() === method.toLowerCase() || editDistance(m.toLowerCase(), method.toLowerCase()) <= 2 ? 3 : 0;
    const inside = isSdkBranch(path) && name.startsWith(`${path}.`) ? 4 : 0;
    if (!methodScore && !inside) continue;
    const shared2 = overlap(prefix, cand.slice(0, -1));
    if (prefix.length && !shared2 && !inside) continue;
    let lead = 0;
    while (lead < parts.length && lead < cand.length && parts[lead] === cand[lead]) lead++;
    const score = methodScore + inside + shared2 + lead * 0.5 - Math.abs(cand.length - parts.length) * 0.25;
    if (!best || score > best.score || score === best.score && name < best.name) best = { name, score };
  }
  return best && best.score >= 6 ? best.name : null;
}
function unknownSdkMessage(path) {
  const suggestion = suggestSdkMethod(path);
  return `autessa.${path} isn't available in Autessa scripts.${suggestion ? ` Did you mean autessa.${suggestion}?` : ""}`;
}
function codeOnly(src) {
  const out = src.split("");
  const blank = (from, to) => {
    for (let k = from; k < to; k++) if (out[k] !== "\n") out[k] = " ";
  };
  const braces = [];
  let depth = 0;
  let i = 0;
  let prev = "";
  const template = (start) => {
    let j = start;
    while (j < src.length && src[j] !== "`") {
      if (src[j] === "\\") j += 2;
      else if (src[j] === "$" && src[j + 1] === "{") {
        blank(start, j);
        braces.push(depth);
        depth++;
        return j + 2;
      } else j++;
    }
    blank(start, j);
    return j + 1;
  };
  while (i < src.length) {
    const c = src[i];
    const n = src[i + 1];
    if (c === "/" && n === "/") {
      const end = src.indexOf("\n", i);
      blank(i, end < 0 ? src.length : end);
      i = end < 0 ? src.length : end;
    } else if (c === "/" && n === "*") {
      const end = src.indexOf("*/", i + 2);
      blank(i, end < 0 ? src.length : end + 2);
      i = end < 0 ? src.length : end + 2;
    } else if (c === "'" || c === '"') {
      let j = i + 1;
      while (j < src.length && src[j] !== c && src[j] !== "\n") j += src[j] === "\\" ? 2 : 1;
      blank(i + 1, j);
      i = j + 1;
      prev = c;
    } else if (c === "`") {
      i = template(i + 1);
      prev = "`";
    } else if (c === "}" && braces.length && braces[braces.length - 1] === depth - 1) {
      braces.pop();
      depth--;
      i = template(i + 1);
      prev = "`";
    } else if (c === "/" && (prev === "" || "(,=:[!&|?{};+-*%<>~^".includes(prev) || /\b(return|typeof|case|in|of)\s*$/.test(src.slice(Math.max(0, i - 8), i)))) {
      let j = i + 1;
      let cls = false;
      while (j < src.length && src[j] !== "\n" && (cls || src[j] !== "/")) {
        if (src[j] === "\\") j++;
        else if (src[j] === "[") cls = true;
        else if (src[j] === "]") cls = false;
        j++;
      }
      blank(i + 1, j);
      i = j + 1;
      prev = "/";
    } else {
      if (c === "{") depth++;
      else if (c === "}") depth--;
      if (!/\s/.test(c)) prev = c;
      i++;
    }
  }
  return out.join("");
}
var USE = /(?<![\w$.])autessa((?:\s*\.\s*[A-Za-z_$][\w$]*)+)(\s*\[\s*(?:(['"])([^'"\n]*)\3|[^\]]*)\s*\])?(\s*\()?/g;
function findUnknownSdkUses(source) {
  const code = codeOnly(source);
  const found = [];
  for (const m of code.matchAll(USE)) {
    const dotted = m[1].replace(/\s+/g, "").slice(1);
    const bracket = m[2];
    const key = bracket && m[3] ? /\[\s*['"]([^'"\n]*)['"]/.exec(source.slice(m.index + m[0].indexOf(bracket), m.index + m[0].length))?.[1] : void 0;
    const called = m[5] !== void 0;
    let path = dotted;
    let ok;
    if (bracket && key !== void 0) {
      path = `${dotted}.${key}`;
      ok = called ? isSdkMethod(path) : isSdkMethod(path) || isSdkBranch(path);
    } else if (bracket) {
      ok = isSdkBranch(dotted);
    } else if (called) {
      ok = isSdkMethod(dotted);
    } else {
      ok = knownReference(dotted);
    }
    if (ok) continue;
    const line = source.slice(0, m.index).split("\n").length;
    const message = bracket && key === void 0 ? `autessa.${dotted}[...] isn't available in Autessa scripts: autessa.${dotted} is not a namespace.${suggestBranch(dotted)}` : unknownSdkMessage(path);
    found.push({ path: bracket && key === void 0 ? dotted : path, line, message });
  }
  return found;
}
function knownReference(dotted) {
  const parts = dotted.split(".");
  for (let i = 1; i <= parts.length; i++) {
    const prefix = parts.slice(0, i).join(".");
    if (isSdkMethod(prefix)) return true;
    if (!isSdkBranch(prefix)) return false;
  }
  return true;
}
function suggestBranch(path) {
  const parts = path.split(".");
  let best = null;
  for (const b of BRANCHES) {
    const cand = b.split(".");
    const score = overlap(parts, cand) - Math.abs(cand.length - parts.length) * 0.25;
    if (score >= 3 && (!best || score > best.score || score === best.score && b < best.name)) best = { name: b, score };
  }
  return best ? ` Did you mean autessa.${best.name}?` : "";
}
function sdkStubProblem(path) {
  if (path === void 0 || path === null) return null;
  const p = String(path);
  if (p.startsWith("poweruser.") || isSdkMethod(p)) return null;
  if (p.startsWith("autessa.") && isSdkMethod(p.slice(8))) return `An sdk stub names "${p}". Name the method without "autessa.": ${p.slice(8)}.`;
  const suggestion = suggestSdkMethod(p);
  return `An sdk stub names autessa.${p}, which isn't available in Autessa scripts, so a test using it can't pass in Autessa.${suggestion ? ` Did you mean autessa.${suggestion}?` : ""}`;
}

// src/harness/core/agent.ts
init_cjs_shims();
var MODEL_TURN_PATH = "/clients/agents/model-turn";
var NO_MODEL_ACCESS = `Running on Autessa's models needs a key: set AUTESSA_API_KEY to a developer key made by a company admin (the free key from https://builder.autessa.com/get-api-key, if you signed up yourself) or an API key with "Run agents locally", or use the stage's deploy key with "Run agents locally". Use --stub to run with stubbed replies.`;
function needsDeployedAgent(stage) {
  return `This agent uses features that run only in Autessa. Run it with --stage ${stage || "<name>"} to chat with it in that stage's tenant.`;
}
var DEFAULT_MAX_ITERATIONS = 30;
var MODEL_NAMES = { SMALL_INSTRUCTION_FOLLOWING: "small", BIG_INSTRUCTION_FOLLOWING: "large" };
var TOOL_NAME = /^[A-Za-z0-9_-]{1,64}$/;
function errorText(body) {
  if (!body || typeof body !== "object") return typeof body === "string" && body ? body : "";
  const e = body.error;
  if (e && typeof e === "object" && e.message) return String(e.message);
  if (typeof e === "string") return e;
  if (body.errorMessage) return String(body.errorMessage);
  if (Array.isArray(body.errors) && body.errors.length) return body.errors.map(String).join("; ");
  return typeof body.message === "string" ? body.message : "";
}
function errorCode(body) {
  if (!body || typeof body !== "object") return "";
  const e = body.error;
  return String((e && typeof e === "object" ? e.code : void 0) ?? body.code ?? body.errorCode ?? "");
}
function modelTurnFailure(a, stage) {
  const s = a.status;
  if (s >= 200 && s < 300) return null;
  if (errorCode(a.body).toUpperCase() === "NEEDS_DEPLOYED_AGENT") return { error: needsDeployedAgent(stage), category: "NEEDS_DEPLOYED_AGENT" };
  const detail = errorText(a.body);
  if (s === 0) return { error: `Could not reach Autessa${detail ? `: ${detail}` : "."}`, category: "CONNECTION_ERROR" };
  if (s === 401) return { error: 'Autessa refused the key (401). Set AUTESSA_API_KEY to a developer key made by a company admin or an API key with "Run agents locally" (Settings > API keys), or use --stub.', category: "AUTH_ERROR" };
  if (s === 403) return { error: `This key can't run model turns (403). Use a developer key made by a company admin, or ask a company admin to give this key "Run agents locally" in Settings (deploy keys too).`, category: "PERMISSION_ERROR" };
  if (s === 402) return { error: "This account is out of credit. Add credit to the account, then try again.", category: "BUDGET_EXCEEDED" };
  if (s === 429) return { error: `Too many model turns for this key (429)${detail ? `: ${detail}` : ""}. Wait a moment, then try again.`, category: "RATE_LIMITED" };
  return { error: `The model turn failed (${s})${detail ? `: ${detail}` : "."}`, category: "MODEL_TURN_FAILED" };
}
var AgentRunner = class {
  constructor(backend) {
    this.backend = backend;
  }
  backend;
  conversations = /* @__PURE__ */ new Map();
  seq = 0;
  reset() {
    this.conversations.clear();
    this.seq = 0;
  }
  /** What the agent sends with each model turn. */
  info(agentName) {
    const a = this.backend.agent(agentName);
    const s = a.settings ?? {};
    const raw = s.model ?? s.customModel?.modelId;
    const model = raw === void 0 || raw === null ? "small" : MODEL_NAMES[String(raw)] ?? String(raw);
    const max = Number(s.maxIterations);
    return {
      logicalId: a.logicalId,
      name: a.name,
      instructions: String(s.agentInstructions ?? s.instructions ?? ""),
      model,
      maxIterations: Number.isInteger(max) && max > 0 ? max : DEFAULT_MAX_ITERATIONS,
      tools: a.toolRefs.map((ref) => {
        const t = this.backend.tool(ref);
        return { name: TOOL_NAME.test(t.name) ? t.name : t.logicalId, description: t.description, inputSchema: t.inputSchema };
      })
    };
  }
  /** Sends a user message. In `stub` mode the whole turn runs now; in `autessa` mode the step asks for a model turn. */
  start(agentName, message, opts = {}) {
    const info = this.info(agentName);
    const mode = opts.models ?? "stub";
    if (mode !== "stub" && mode !== "autessa") throw new Error(`models must be "stub" or "autessa", not "${String(mode)}".`);
    let c = opts.conversationId ? this.conversations.get(opts.conversationId) : void 0;
    if (c && c.agent !== info.logicalId) throw new Error(`Conversation ${c.id} belongs to agent ${c.agent}.`);
    if (!c) {
      c = {
        id: opts.conversationId ?? `local-conv-${++this.seq}`,
        agent: info.logicalId,
        mode,
        messages: [],
        turns: 0,
        maxIterations: info.maxIterations,
        as: opts.as
      };
      this.conversations.set(c.id, c);
    }
    c.mode = mode;
    c.turns = 0;
    if (opts.maxIterations !== void 0) c.maxIterations = opts.maxIterations;
    if (opts.as !== void 0) c.as = opts.as;
    if (opts.appUser !== void 0) c.appUser = opts.appUser;
    c.messages.push({ role: "user", content: message });
    return this.advance(c, [], []);
  }
  /** Passes the answer to the step's `modelTurn` and runs what it asks for. */
  step(conversationId, answer) {
    const c = this.conversations.get(conversationId);
    if (!c) throw new Error(`No conversation ${conversationId}.`);
    const failed = modelTurnFailure(answer, this.backend.firstStage());
    if (failed) return this.finish(c, { content: null, toolCalls: [], stopReason: "error", blocked: false, safeReply: null, error: failed.error, errorCategory: failed.category }, [], []);
    return this.handle(c, this.fromEndpoint(answer.body ?? {}), [], []);
  }
  /** Runs a whole turn in one call. `autessa` mode needs `modelTurn` (or the host's). */
  chat(agentName, message, opts = {}, modelTurn) {
    const call = modelTurn ?? this.backend.hostModelTurn();
    let s = this.start(agentName, message, opts);
    const ran = [...s.toolCalls];
    const logs = [...s.logs];
    while (!s.done) {
      if (!call) {
        const c = this.conversations.get(s.conversationId);
        return this.finish(c, { content: null, toolCalls: [], stopReason: "error", blocked: false, safeReply: null, error: NO_MODEL_ACCESS, errorCategory: "NO_CREDENTIALS" }, ran, logs);
      }
      s = this.step(s.conversationId, call(s.modelTurn));
      ran.push(...s.toolCalls);
      logs.push(...s.logs);
    }
    return { ...s, toolCalls: ran, logs };
  }
  /** The conversation so far. */
  messages(conversationId) {
    return JSON.parse(JSON.stringify(this.conversations.get(conversationId)?.messages ?? []));
  }
  request(c) {
    const info = this.info(c.agent);
    const appUser = c.appUser ? { ...c.appUser.id ? { id: String(c.appUser.id) } : {}, ...c.appUser.email ? { email: String(c.appUser.email) } : {} } : null;
    return {
      agent: JSON.parse(JSON.stringify(this.backend.agent(c.agent).settings ?? {})),
      messages: JSON.parse(JSON.stringify(c.messages)),
      tools: info.tools,
      variables: this.backend.variableValues(),
      ...appUser && Object.keys(appUser).length ? { appUser } : {}
    };
  }
  advance(c, ran, logs) {
    if (c.mode === "autessa") {
      this.backend.recordCall("model", { agent: c.agent, turn: c.turns + 1, mode: "autessa" });
      return this.pending(c, ran, logs);
    }
    return this.handle(c, this.fromStub(c), ran, logs);
  }
  pending(c, ran, logs) {
    return { conversationId: c.id, agent: c.agent, done: false, modelTurn: this.request(c), reply: null, blocked: false, stopReason: null, error: null, errorCategory: null, toolCalls: ran, turns: c.turns, logs };
  }
  finish(c, r, ran, logs) {
    return {
      conversationId: c.id,
      agent: c.agent,
      done: true,
      modelTurn: null,
      reply: r.blocked ? r.safeReply ?? r.content : r.content,
      blocked: r.blocked,
      stopReason: r.stopReason,
      error: r.error,
      errorCategory: r.errorCategory,
      toolCalls: ran,
      turns: c.turns,
      logs
    };
  }
  /** One model reply: finish, or run its tool calls and ask again. */
  handle(c, r, ran, logs) {
    for (; ; ) {
      c.turns++;
      if (r.error) return this.finish(c, { ...r, stopReason: "error" }, ran, logs);
      if (r.blocked) {
        c.messages.push({ role: "assistant", content: r.safeReply ?? r.content });
        return this.finish(c, { ...r, stopReason: "blocked" }, ran, logs);
      }
      if (!r.toolCalls.length) {
        c.messages.push({ role: "assistant", content: r.content });
        return this.finish(c, { ...r, stopReason: r.stopReason ?? "end_turn" }, ran, logs);
      }
      c.messages.push({ role: "assistant", content: r.content, toolCalls: r.toolCalls });
      for (const call of r.toolCalls) {
        const run = this.runTool(c, call, logs);
        ran.push(run);
        c.messages.push({ role: "tool", content: run.ok ? run.result ?? "" : `Error: ${run.error}`, toolCallId: call.id });
      }
      if (c.turns >= c.maxIterations) return this.finish(c, { ...r, stopReason: "max_iterations" }, ran, logs);
      if (c.mode === "autessa") {
        this.backend.recordCall("model", { agent: c.agent, turn: c.turns + 1, mode: "autessa" });
        return this.pending(c, ran, logs);
      }
      r = this.fromStub(c);
    }
  }
  runTool(c, call, logs) {
    const info = this.info(c.agent);
    const agent = this.backend.agent(c.agent);
    const ref = agent.toolRefs.find((t) => {
      const tool = this.backend.tool(t);
      return tool.name === call.name || tool.logicalId === call.name;
    });
    let args2 = call.arguments;
    if (typeof args2 === "string") {
      try {
        args2 = args2.trim() ? JSON.parse(args2) : {};
      } catch {
        args2 = {};
      }
    }
    if (!args2 || typeof args2 !== "object" || Array.isArray(args2)) args2 = {};
    if (!ref) {
      const error = `The agent has no tool named "${call.name}". Its tools: ${info.tools.map((t) => t.name).join(", ") || "none"}.`;
      this.backend.recordCall("tool", { tool: null, name: call.name, inputs: args2, agent: c.agent });
      return { id: call.id, name: call.name, tool: null, arguments: args2, ok: false, result: null, error };
    }
    this.backend.recordCall("tool", { tool: ref, inputs: JSON.parse(JSON.stringify(args2)), agent: c.agent });
    const r = this.backend.run(ref, args2, { ...c.as !== void 0 ? { as: c.as } : {}, environment: { AUTESSA_AGENT_NAME: agent.name } });
    logs.push(...r.logs);
    return { id: call.id, name: call.name, tool: ref, arguments: args2, ok: r.ok, result: r.response, error: r.error };
  }
  toolCallsOf(list) {
    if (!Array.isArray(list)) return [];
    return list.map((t) => ({ id: String(t?.id ?? `call-${++this.seq}`), name: String(t?.name ?? ""), arguments: t?.arguments ?? t?.input ?? {} }));
  }
  fromEndpoint(body) {
    const m = body.message ?? {};
    const content = typeof m.content === "string" ? m.content : null;
    if (body.blocked) {
      return { content, toolCalls: [], stopReason: "blocked", blocked: true, safeReply: typeof body.safeReply === "string" ? body.safeReply : null, error: null, errorCategory: null };
    }
    return { content, toolCalls: this.toolCallsOf(m.toolCalls), stopReason: body.stopReason ?? null, blocked: false, safeReply: null, error: null, errorCategory: null };
  }
  /** A model turn answered by an `agents` stub: text, `{content, toolCalls}`, `{blocked, safeReply}` or `{error}`. */
  fromStub(c) {
    const last = [...c.messages].reverse().find((m) => m.role === "user");
    const request = { agent: c.agent, message: String(last?.content ?? ""), turn: c.turns + 1 };
    this.backend.recordCall("model", { agent: c.agent, turn: c.turns + 1, mode: "stub" });
    const found = this.backend.stubReply("agent", request);
    const base = { content: null, toolCalls: [], stopReason: null, blocked: false, safeReply: null, error: null, errorCategory: null };
    if (!found.found) {
      if (this.backend.lenient) return { ...base, content: `(local reply from ${this.info(c.agent).name}: no model runs here)` };
      this.backend.noteUnstubbed(`agent ${c.agent}: ${String(request.message).slice(0, 80)}`);
      return { ...base, error: `No agent stub matched ${c.agent}. Add one with stubs.agents in the test case or harness.agent(...).`, errorCategory: "NOT_STUBBED" };
    }
    const reply = found.reply;
    if (typeof reply === "string") return { ...base, content: reply };
    if (!reply || typeof reply !== "object") return { ...base, content: JSON.stringify(reply) };
    if (reply.error) return { ...base, error: String(reply.error.message ?? reply.error), errorCategory: String(reply.error.code ?? "AGENT_FAILED") };
    if (reply.blocked) return { ...base, blocked: true, safeReply: typeof reply.safeReply === "string" ? reply.safeReply : null, content: reply.content ?? null };
    const content = reply.content === void 0 || reply.content === null ? null : typeof reply.content === "string" ? reply.content : JSON.stringify(reply.content);
    const toolCalls = this.toolCallsOf(reply.toolCalls);
    return { ...base, content: content ?? (toolCalls.length ? null : JSON.stringify(reply)), toolCalls, stopReason: reply.stopReason ?? null };
  }
};

// src/harness/core/bank.ts
init_cjs_shims();
var NETWORKS = /* @__PURE__ */ new Set(["ach", "same-day-ach", "rtp"]);
var MAX_AMOUNT_CENTS = 9999999999;
var RECONNECT = /* @__PURE__ */ new Set(["NEEDS_RECONNECT", "NEEDS_REAUTH"]);
var FIXTURE_KEYS = ["enabled", "connections", "paymentsProvider", "app"];
var CONNECTION_KEYS = ["connectorId", "name", "institutionName", "status", "owner", "sharedWith", "accounts", "transactions"];
var SHARING_KEYS = ["company", "users", "teams", "apps"];
var DEFAULT_OWNER = "owner";
var BankError = class extends Error {
  constructor(code, message, status, retryable = false) {
    super(message);
    this.code = code;
    this.status = status;
    this.retryable = retryable;
  }
  code;
  status;
  retryable;
};
var badInput = (message) => new BankError("BAD_INPUT", message, 400);
var notFound = () => new BankError("CONNECTOR_NOT_FOUND", "Bank connection not found, or it isn't shared with the person or app this call runs as.", 404);
function unknownKeys(o, allowed, where) {
  if (!o || typeof o !== "object" || Array.isArray(o)) throw new Error(`${where} must be an object.`);
  for (const k of Object.keys(o)) if (!allowed.includes(k)) throw new Error(`${where}: unknown key "${k}". Expected one of: ${allowed.join(", ")}.`);
}
function stringList(v, where) {
  if (v === void 0) return;
  if (!Array.isArray(v) || v.some((x) => typeof x !== "string" || x === "")) throw new Error(`${where} must be a list of names.`);
}
function last4(mask) {
  if (mask === void 0 || mask === null) return null;
  const s = String(mask);
  return s.length <= 4 ? s : s.slice(-4);
}
function args(json) {
  if (json === void 0 || json === null || json === "") return {};
  if (typeof json === "object" && !Array.isArray(json)) return json;
  try {
    const o = JSON.parse(String(json));
    if (o && typeof o === "object" && !Array.isArray(o)) return o;
  } catch {
  }
  throw badInput("Arguments must be a JSON object.");
}
function wholeNumber(v, key) {
  if (v === void 0 || v === null) return null;
  const n = typeof v === "number" ? v : Number(String(v).trim());
  if (!Number.isInteger(n)) throw badInput(`${key} must be a whole number.`);
  return n;
}
var FakeBank = class _FakeBank {
  constructor(now, sha256) {
    this.now = now;
    this.sha256 = sha256;
  }
  now;
  sha256;
  fixture = null;
  transfers = [];
  events = [];
  seq = 0;
  /** Replaces the fake's connections (and forgets transfers). Null turns the fake back to "no banks". */
  load(fixture) {
    this.transfers = [];
    this.events = [];
    this.seq = 0;
    if (fixture === void 0 || fixture === null) {
      this.fixture = null;
      return;
    }
    if (fixture && typeof fixture === "object" && "grants" in fixture) {
      throw new Error("bank.grants: bank connections have no grants. A bank connection is a normal connector: share it with a person, team, app or the company in the connection's sharedWith.");
    }
    unknownKeys(fixture, FIXTURE_KEYS, "bank");
    (fixture.connections ?? []).forEach((c, i) => {
      unknownKeys(c, CONNECTION_KEYS, `bank.connections[${i}]`);
      if (c.connectorId === void 0 || c.connectorId === null || c.connectorId === "") throw new Error(`bank.connections[${i}] needs a connectorId.`);
      for (const a of c.accounts ?? []) if (!a?.accountId) throw new Error(`bank.connections[${i}]: every account needs an accountId.`);
      if (c.owner !== void 0 && (typeof c.owner !== "string" || c.owner === "")) throw new Error(`bank.connections[${i}].owner must be a user id or email.`);
      if (c.sharedWith !== void 0) {
        unknownKeys(c.sharedWith, SHARING_KEYS, `bank.connections[${i}].sharedWith`);
        if (c.sharedWith.company !== void 0 && typeof c.sharedWith.company !== "boolean") throw new Error(`bank.connections[${i}].sharedWith.company must be true or false.`);
        for (const k of ["users", "teams", "apps"]) stringList(c.sharedWith[k], `bank.connections[${i}].sharedWith.${k}`);
      }
    });
    const provider = fixture.paymentsProvider ?? "NACHA";
    if (!["NACHA", "MOOV", "DWOLLA", "NONE"].includes(provider)) throw new Error("bank.paymentsProvider must be NACHA, MOOV, DWOLLA or NONE.");
    this.fixture = JSON.parse(JSON.stringify(fixture));
  }
  /** The app visitors arrive through, when the fixture names one. */
  appName() {
    return this.fixture?.app;
  }
  // ---------------------------------------------------------------- Script helpers: bank.* and payments.*
  /** `bank.<method>` / `payments.<method>` from a tool run. Answers the platform's JSON text, never throws a BankError. */
  script(helper, method, a, caller) {
    try {
      const data = helper === "bank" ? this.bankHelper(method, a, caller) : this.paymentsHelper(method, a, caller);
      return JSON.stringify({ success: true, data });
    } catch (e) {
      if (!(e instanceof BankError)) throw e;
      return JSON.stringify({ success: false, code: e.code, error: e.message, retryable: e.retryable });
    }
  }
  /** Whether the helper has this method (an unknown one is a TypeError in the script, as on the platform). */
  static has(helper, method) {
    const methods = {
      bank: ["accounts", "balances", "transactionsSync", "identityMatch", "authNumbers"],
      payments: ["authorize", "debit", "credit", "status", "events", "nachaFile"]
    };
    return (methods[helper] ?? []).includes(method);
  }
  /**
   * `connector.listConnectors()` when the fake holds a bank fixture: the bank connections the caller may use, in the
   * platform's shape. (The fake holds only bank connections; stub the call to list others.) Null without a fixture.
   */
  listConnectors(caller) {
    if (!this.fixture) return null;
    const usable = (this.fixture.connections ?? []).filter((c) => this.mayUse(caller, c));
    return JSON.stringify({
      success: true,
      connectors: usable.map((c) => ({
        connectorId: String(c.connectorId),
        connectorSqid: String(c.connectorId),
        legacyConnectorId: c.connectorId,
        connectorName: c.name ?? c.institutionName ?? "Bank account",
        connectorType: "PLAID_BANK",
        isActive: true
      }))
    });
  }
  bankHelper(method, a, caller) {
    const id = this.connectorIdOf(a[0]);
    switch (method) {
      case "accounts":
        return this.accounts(caller, id);
      case "balances": {
        const o = args(a[1]);
        return this.balances(caller, id, Array.isArray(o.accountIds) ? o.accountIds.map(String) : null);
      }
      case "transactionsSync": {
        const o = args(a[1]);
        return this.transactionsSync(caller, id, o.cursor ?? null, wholeNumber(o.count, "count"));
      }
      case "identityMatch":
        return this.identityMatch(caller, id, args(a[1]));
      case "authNumbers":
        return this.authNumbers(caller, id, a[1] === void 0 || a[1] === null ? null : String(a[1]));
      default:
        throw new Error(`bank.${method} isn't a bank helper method.`);
    }
  }
  paymentsHelper(method, a, caller) {
    switch (method) {
      case "authorize": {
        const o = args(a[0]);
        const direction = String(o.direction ?? "").toUpperCase();
        if (direction !== "DEBIT" && direction !== "CREDIT") throw badInput("direction must be DEBIT or CREDIT.");
        return this.move(caller, direction, o, false);
      }
      case "debit":
        return this.move(caller, "DEBIT", args(a[0]), true);
      case "credit":
        return this.move(caller, "CREDIT", args(a[0]), true);
      case "status":
        return this.view(this.readable(caller, a[0] === void 0 || a[0] === null ? null : String(a[0])));
      case "events": {
        const o = args(a[0]);
        return this.transferEvents(caller, wholeNumber(o.afterId, "afterId") ?? 0, wholeNumber(o.limit, "limit") ?? 100);
      }
      case "nachaFile":
        return this.nachaFile(caller, args(a[0]));
      default:
        throw new Error(`payments.${method} isn't a payments helper method.`);
    }
  }
  // ---------------------------------------------------------------- App REST: /autessa_poweruser/...
  /**
   * One `/autessa_poweruser/connectors/bank/*` or `/autessa_poweruser/payments/transfers/*` call, as the request's
   * acting identity. `route` is the path after `/autessa_poweruser/`. Answers the platform's HTTP status and body, or
   * null for a route the platform doesn't have.
   */
  appCall(route, body, caller) {
    const b = body && typeof body === "object" ? body : {};
    const run = (fn) => {
      try {
        return { status: 200, body: { data: fn() } };
      } catch (e) {
        if (!(e instanceof BankError)) throw e;
        return { status: e.status, body: { errors: [e.message], code: e.code, errorCode: e.code, retryable: e.retryable } };
      }
    };
    switch (route) {
      case "connectors/bank/list":
        return run(() => this.list(caller));
      case "connectors/bank/accounts":
        return run(() => this.accounts(caller, this.connectorIdOf(b.connectorId), b.refresh === true || b.refresh === "true"));
      case "connectors/bank/balances":
        return run(() => this.balances(caller, this.connectorIdOf(b.connectorId), this.stringList(b.accountIds, "accountIds")));
      case "connectors/bank/transactions/sync":
        return run(() => this.transactionsSync(caller, this.connectorIdOf(b.connectorId), b.cursor ?? null, wholeNumber(b.count, "count")));
      case "connectors/bank/identity/match":
        return run(() => this.identityMatch(caller, this.connectorIdOf(b.connectorId), b));
      case "payments/transfers/list":
        return run(() => this.transferList(caller, wholeNumber(b.limit, "limit") ?? 50));
      case "payments/transfers/get":
        return run(() => this.view(this.readable(caller, b.transferId === void 0 || b.transferId === null ? null : String(b.transferId))));
      case "payments/transfers/events":
        return run(() => this.transferEvents(caller, wholeNumber(b.afterId, "afterId") ?? 0, wholeNumber(b.limit, "limit") ?? 100));
      default:
        return null;
    }
  }
  /** A connector id: the sqid or the number, as the platform takes both. */
  connectorIdOf(v) {
    if (v === void 0 || v === null || String(v).trim() === "") throw badInput("connectorId is required.");
    return String(v).trim();
  }
  stringList(v, key) {
    if (v === void 0 || v === null) return null;
    if (!Array.isArray(v)) throw badInput(`${key} must be a list.`);
    return v.map(String);
  }
  // ---------------------------------------------------------------- The rule
  requireEnabled() {
    const f = this.fixture;
    if (f && f.enabled === false) throw new BankError("NOT_ENABLED", "Bank accounts aren't available on this deployment.", 403);
    return f ?? {};
  }
  /**
   * The normal connector rule (`connector.getAuth`'s): a person uses what they own or was shared with them, a team
   * they're in, or the company; a visitor with no person uses what was shared with the app or the company; a run
   * with neither uses only what was shared with the company.
   */
  mayUse(caller, c) {
    const s = c.sharedWith ?? {};
    if (s.company === true) return true;
    if (caller.person) {
      const ids = caller.person.ids;
      if (ids.includes(c.owner ?? DEFAULT_OWNER)) return true;
      if ((s.users ?? []).some((u) => ids.includes(u))) return true;
      return (s.teams ?? []).some((t) => caller.person.teams.includes(t));
    }
    return caller.app !== null && (s.apps ?? []).some((a) => caller.app.includes(a));
  }
  /** The connection, if the caller may use it; else CONNECTOR_NOT_FOUND, exactly as for a missing one. */
  use(caller, id) {
    const c = (this.requireEnabled().connections ?? []).find((x) => String(x.connectorId) === id);
    if (!c || !this.mayUse(caller, c)) throw notFound();
    return c;
  }
  /** The bank answered: a connection that needs reconnecting can't reach it. */
  reachable(c) {
    if (RECONNECT.has(String(c.status))) {
      throw new BankError("NEEDS_RECONNECT", "This bank connection needs to be reconnected by its owner on the Connectors tab.", 409);
    }
  }
  account(c, accountId) {
    if (!accountId) throw badInput("accountId is required.");
    const a = (c.accounts ?? []).find((x) => x.accountId === accountId);
    if (!a) throw new BankError("NOT_FOUND", "Account not found on this bank connection.", 404);
    return a;
  }
  static accountView(a) {
    return { accountId: a.accountId, mask: last4(a.mask), name: a.name ?? null, officialName: a.officialName ?? null, type: a.type ?? null, subtype: a.subtype ?? null };
  }
  static sharingLevel(c) {
    const s = c.sharedWith ?? {};
    if (s.company === true) return "COMPANY";
    return (s.users ?? []).length || (s.teams ?? []).length || (s.apps ?? []).length ? "SPECIFIC_MEMBER" : "PRIVATE";
  }
  // ---------------------------------------------------------------- bank
  /** The connections the caller may use, as `/autessa_poweruser/connectors/bank/list` answers them. */
  list(caller) {
    return (this.requireEnabled().connections ?? []).filter((c) => this.mayUse(caller, c)).map((c) => ({
      connectorId: String(c.connectorId),
      name: c.name ?? c.institutionName ?? "Bank account",
      institutionName: c.institutionName ?? null,
      status: RECONNECT.has(String(c.status)) ? "NEEDS_REAUTH" : c.status ?? "HEALTHY",
      lastErrorCode: null,
      linkedAt: null,
      lastSyncAt: null,
      accounts: (c.accounts ?? []).map(_FakeBank.accountView),
      ownerId: c.owner ?? DEFAULT_OWNER,
      sharingLevel: _FakeBank.sharingLevel(c)
    }));
  }
  accounts(caller, connectorId, refresh = false) {
    const c = this.use(caller, connectorId);
    if (refresh) this.reachable(c);
    return (c.accounts ?? []).map(_FakeBank.accountView);
  }
  balances(caller, connectorId, accountIds) {
    const c = this.use(caller, connectorId);
    this.reachable(c);
    const wanted = accountIds && accountIds.length ? accountIds.map((id) => this.account(c, id)) : c.accounts ?? [];
    return wanted.map((a) => ({ accountId: a.accountId, mask: last4(a.mask), currentCents: a.currentCents ?? null, availableCents: a.availableCents ?? null, currency: a.currency ?? "USD" }));
  }
  transactionsSync(caller, connectorId, cursor, count) {
    const c = this.use(caller, connectorId);
    this.reachable(c);
    let start = 0;
    if (cursor !== null && cursor !== void 0 && cursor !== "") {
      const m = /^local-cursor-(\d+)$/.exec(String(cursor));
      if (!m) throw new BankError("CURSOR_RESET", "This cursor is no longer valid. Start again without a cursor.", 409);
      start = Number(m[1]);
    }
    const size = Math.max(1, Math.min(500, count ?? 100));
    const all = c.transactions ?? [];
    const page = all.slice(start, start + size);
    const next = start + page.length;
    return {
      added: page.map((t) => ({
        transactionId: t.transactionId,
        accountId: t.accountId,
        amountCents: t.amountCents,
        currency: t.currency ?? "USD",
        date: t.date,
        authorizedDate: t.authorizedDate ?? null,
        name: t.name ?? null,
        merchantName: t.merchantName ?? null,
        pending: t.pending === true,
        category: t.category ?? null,
        originalDescription: t.originalDescription ?? null,
        accountOwner: t.accountOwner ?? null,
        counterparty: t.counterparty ?? null
      })),
      modified: [],
      removed: [],
      nextCursor: `local-cursor-${next}`,
      hasMore: next < all.length
    };
  }
  identityMatch(caller, connectorId, q) {
    const c = this.use(caller, connectorId);
    this.reachable(c);
    const a = this.account(c, q.accountId === void 0 || q.accountId === null ? null : String(q.accountId));
    if (a.identityScores) return { accountId: a.accountId, scores: { ...a.identityScores } };
    const same2 = (x, y) => String(x ?? "").trim().toLowerCase() === String(y ?? "").trim().toLowerCase() ? 100 : 0;
    const scores = {};
    if (q.legalName != null) scores["legalName"] = same2(q.legalName, a.owner?.legalName);
    if (q.email != null) scores["emailAddress"] = same2(q.email, a.owner?.email);
    if (q.phone != null) scores["phoneNumber"] = same2(String(q.phone).replace(/\D/g, ""), String(a.owner?.phone ?? "").replace(/\D/g, ""));
    return { accountId: a.accountId, scores };
  }
  /** Scripts only (no REST route): the full numbers of one account. */
  authNumbers(caller, connectorId, accountId) {
    const c = this.use(caller, connectorId);
    this.reachable(c);
    const a = this.account(c, accountId);
    return { accountId: a.accountId, mask: last4(a.mask), routingNumber: a.routingNumber ?? null, accountNumber: a.accountNumber ?? null, wireRoutingNumber: a.wireRoutingNumber ?? null };
  }
  // ---------------------------------------------------------------- payments
  move(caller, direction, o, submit) {
    const connectorId = this.connectorIdOf(o.connectorId);
    const c = this.use(caller, connectorId);
    const amount = wholeNumber(o.amountCents, "amountCents");
    if (amount === null) throw badInput("amountCents is required.");
    if (amount <= 0 || amount > MAX_AMOUNT_CENTS) throw badInput("amountCents must be a positive whole number of cents.");
    const key = o.idempotencyKey === void 0 || o.idempotencyKey === null ? "" : String(o.idempotencyKey);
    if (!key.trim() || key.length > 128) throw badInput("idempotencyKey is required (1-128 characters): reuse it to retry safely.");
    const network = o.network === void 0 || o.network === null ? "ach" : String(o.network).trim().toLowerCase();
    if (!NETWORKS.has(network)) throw badInput("network must be ach, same-day-ach or rtp.");
    const description = o.description === void 0 || o.description === null ? null : String(o.description).trim();
    if (description !== null && description.length > 80) throw badInput("description is at most 80 characters.");
    const account = this.account(c, o.accountId === void 0 || o.accountId === null ? null : String(o.accountId));
    let t = this.transfers.find((x) => x.idempotencyKey === key);
    if (t) {
      if (t.direction !== direction || t.amountCents !== amount || t.accountId !== account.accountId || t.connectorId !== connectorId) {
        throw badInput("That idempotencyKey was already used for a different transfer.");
      }
      if (!submit || t.status !== "AUTHORIZED") return this.view(t);
    } else {
      const provider = this.fixture?.paymentsProvider ?? "NACHA";
      if (provider === "NONE") throw new BankError("TRANSFER_NOT_ENABLED", "Payments aren't set up for this company yet.", 409);
      this.reachable(c);
      const now = this.now();
      t = {
        transferId: `pt_local_${++this.seq}`,
        provider,
        direction,
        network,
        amountCents: amount,
        currency: "USD",
        connectorId,
        accountId: account.accountId,
        description,
        status: "AUTHORIZED",
        failureCode: null,
        failureReason: null,
        expectedOn: null,
        createdAt: now,
        updatedAt: now,
        idempotencyKey: key
      };
      if (direction === "DEBIT" && typeof account.availableCents === "number" && amount > account.availableCents) {
        t.status = "DECLINED";
        t.failureCode = "NSF";
        t.failureReason = "Not enough funds in the account.";
      }
      this.transfers.push(t);
      this.event(t, "AUTHORIZATION", null);
      if (t.status === "DECLINED" || !submit) return this.view(t);
    }
    t.status = t.provider === "NACHA" ? "PENDING_FILE" : "PENDING";
    t.updatedAt = this.now();
    this.event(t, "CREATED", null);
    return this.view(t);
  }
  event(t, type, code) {
    this.events.push({ eventId: this.events.length + 1, transferId: t.transferId, type, status: t.status, code, at: this.now() });
  }
  /** A transfer is readable by whoever may use its connection. */
  mayRead(caller, t) {
    const c = (this.fixture?.connections ?? []).find((x) => String(x.connectorId) === t.connectorId);
    return c !== void 0 && this.mayUse(caller, c);
  }
  readable(caller, transferId) {
    this.requireEnabled();
    if (!transferId) throw badInput("transferId is required.");
    const t = this.transfers.find((x) => x.transferId === transferId.trim());
    if (!t || !this.mayRead(caller, t)) throw new BankError("NOT_FOUND", "Transfer not found.", 404);
    return t;
  }
  transferList(caller, limit) {
    this.requireEnabled();
    const newest = [...this.transfers].reverse().filter((t) => this.mayRead(caller, t));
    return newest.slice(0, Math.max(1, Math.min(200, limit))).map((t) => this.view(t));
  }
  transferEvents(caller, afterId, limit) {
    this.requireEnabled();
    const rows = this.events.filter((e) => e.eventId > afterId).slice(0, Math.max(1, Math.min(500, limit)));
    const out = [];
    let last = afterId;
    for (const e of rows) {
      last = e.eventId;
      const t = this.transfers.find((x) => x.transferId === e.transferId);
      if (t && this.mayRead(caller, t)) out.push({ ...e });
    }
    return { events: out, nextAfterId: last };
  }
  nachaFile(caller, o) {
    const connectorId = this.connectorIdOf(o.connectorId);
    this.use(caller, connectorId);
    if (o.effectiveDate != null && !/^\d{4}-\d{2}-\d{2}$/.test(String(o.effectiveDate))) throw badInput("effectiveDate must be YYYY-MM-DD.");
    const pending2 = this.transfers.filter((t) => t.provider === "NACHA" && t.status === "PENDING_FILE" && t.connectorId === connectorId);
    if (!pending2.length) throw badInput("No transfers are waiting for a NACHA file on this connection.");
    const debit = pending2.filter((t) => t.direction === "DEBIT").reduce((n, t) => n + t.amountCents, 0);
    const credit = pending2.filter((t) => t.direction === "CREDIT").reduce((n, t) => n + t.amountCents, 0);
    const content = [
      `LOCAL NACHA STAND-IN effectiveDate=${String(o.effectiveDate ?? "")} company=${String(o.originator?.companyName ?? "")}`,
      ...pending2.map((t) => `${t.direction} ${t.transferId} account=${t.accountId} amountCents=${t.amountCents}`),
      `TOTAL debitCents=${debit} creditCents=${credit} entries=${pending2.length}`
    ].join("\n");
    const fileId = `nf_local_${++this.seq}`;
    for (const t of pending2) {
      t.status = "IN_FILE";
      t.updatedAt = this.now();
      this.event(t, "STATUS", null);
    }
    return { fileId, content, sha256: this.sha256(content), entryCount: pending2.length, totalDebitCents: debit, totalCreditCents: credit, transferIds: pending2.map((t) => t.transferId) };
  }
  view(t) {
    return {
      transferId: t.transferId,
      provider: t.provider,
      direction: t.direction,
      network: t.network,
      amountCents: t.amountCents,
      currency: t.currency,
      connectorId: t.connectorId,
      accountId: t.accountId,
      description: t.description,
      status: t.status,
      failureCode: t.failureCode,
      failureReason: t.failureReason,
      expectedOn: t.expectedOn,
      createdAt: t.createdAt,
      updatedAt: t.updatedAt
    };
  }
};

// src/harness/core/backend.ts
var HARNESS_VERSION = "1";
var DEFAULT_TIME_LIMIT_SECONDS = 60;
var DEFAULT_CLOCK = "2026-01-15T12:00:00.000Z";
var COMPANY_ID = "1000";
var ScriptThrow = class extends Error {
  constructor(message, errorName = "Error") {
    super(message);
    this.errorName = errorName;
  }
  errorName;
};
var BASE62 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
function wholeNumber2(v) {
  return typeof v === "number" && Number.isInteger(v) ? v : null;
}
function randomTokenArgs(length, alphabet) {
  const n = wholeNumber2(length);
  if (n === null || n < 1 || n > 1024) throw new ScriptThrow("randomToken length must be a whole number from 1 to 1024.", "IllegalArgumentException");
  if (alphabet === null || alphabet === void 0) return { length: n, alphabet: BASE62 };
  if (typeof alphabet !== "string") throw new ScriptThrow("randomToken alphabet must be a string of 2 to 256 unique characters.", "IllegalArgumentException");
  const chars = Array.from(alphabet);
  if (chars.length < 2 || chars.length > 256 || new Set(chars).size !== chars.length) throw new ScriptThrow("randomToken alphabet must be a string of 2 to 256 unique characters.", "IllegalArgumentException");
  return { length: n, alphabet };
}
function randomBytesArgs(n, encoding) {
  const count = wholeNumber2(n);
  if (count === null || count < 1 || count > 4096) throw new ScriptThrow("randomBytes n must be a whole number from 1 to 4096.", "IllegalArgumentException");
  const e = typeof encoding === "string" ? encoding.trim().toLowerCase() : "";
  if (e !== "hex" && e !== "base64" && e !== "base64url") throw new ScriptThrow("randomBytes encoding must be hex, base64 or base64url.", "IllegalArgumentException");
  return { n: count, encoding: e };
}
var REF_TOKEN = /\{\{\s*ref:([A-Za-z][A-Za-z0-9_.-]*)\s*\}\}/g;
var SECRET_TOKEN = /\{\{\s*secret:([A-Za-z][A-Za-z0-9_.-]{0,99})\s*\}\}/g;
var VAR_TOKEN = /\{\{\s*([A-Za-z_][A-Za-z0-9_.-]*)\s*\}\}/g;
var ROW_PLACEHOLDER = /^(user|principal)\./;
var LONE_VAR = /^@@\{([^}:]+)\}$/;
var ANY_VAR = /@@\{([^}:]+)(?::([^}]*))?\}/g;
var MAX_DEPTH = 32;
function fakeId(prefix, logicalId) {
  let h = 2166136261;
  for (let i = 0; i < logicalId.length; i++) {
    h ^= logicalId.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return `${prefix}${(h >>> 0).toString(36)}`;
}
function clone(v) {
  return v === void 0 ? v : JSON.parse(JSON.stringify(v));
}
function mapStrings(x, f) {
  if (typeof x === "string") return f(x);
  if (Array.isArray(x)) return x.map((v) => mapStrings(v, f));
  if (x && typeof x === "object") {
    const out = {};
    for (const k of Object.keys(x)) out[k] = mapStrings(x[k], f);
    return out;
  }
  return x;
}
function plainRow(r) {
  return { id: r.id, ...clone(r.values) };
}
function parseJson(text) {
  if (text === null) return null;
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}
function inputSchemaOf(def) {
  if (def.inputSchema && typeof def.inputSchema === "object") return def.inputSchema;
  const args2 = def.arguments ?? {};
  const properties = {};
  const required = [];
  for (const k of Object.keys(args2)) {
    const a = args2[k] ?? {};
    properties[k] = { ...a.argumentSchema ?? { type: "string" }, ...a.description ? { description: String(a.description) } : {} };
    if (a.isRequired) required.push(k);
  }
  return { type: "object", properties, ...required.length ? { required } : {} };
}
function urlMatches(pattern, url) {
  if (!pattern.includes("*")) return pattern === url || url.startsWith(pattern.endsWith("/") ? pattern : `${pattern}?`);
  const re = pattern.replace(/[.+?^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*");
  return new RegExp(`^${re}$`).test(url);
}
function hostOf(url) {
  const m = /^([A-Za-z][A-Za-z0-9+.-]*):\/\/(?:[^/?#@]*@)?(\[[^\]]*\]|[^/?#:]*)/.exec(url);
  return m ? { scheme: m[1].toLowerCase(), host: m[2].toLowerCase() } : null;
}
function isPrivateHost(host) {
  if (host === "localhost" || host === "[::1]" || host.endsWith(".local") || host.endsWith(".internal") || host.endsWith(".localhost")) return true;
  const m = /^(\d+)\.(\d+)\.\d+\.\d+$/.exec(host);
  if (!m) return false;
  const a = Number(m[1]);
  const b = Number(m[2]);
  return a === 0 || a === 10 || a === 127 || a === 192 && b === 168 || a === 172 && b >= 16 && b <= 31 || a === 169 && b === 254;
}
var Backend = class {
  constructor(input, host) {
    this.input = input;
    this.host = host;
    this.clockMs = Date.parse(DEFAULT_CLOCK);
    this.secrets = input.secrets ?? {};
    this.timeLimitMs = (input.timeLimitSeconds ?? DEFAULT_TIME_LIMIT_SECONDS) * 1e3;
    this.lenient = input.lenientStubs === true;
    this.agentRunner = new AgentRunner(this);
    this.bank = new FakeBank(() => this.isoNow(), (s) => host.sha256(s, "HEX"));
    this.store = new Store(() => this.isoNow(), (s) => host.sha256(s, "HEX"));
    const res = input.manifest.resources ?? {};
    for (const t of res.tables ?? []) {
      const def = tableDefOf(t, fakeId("tb", String(t.logicalId)));
      this.store.add(def);
      this.tablesById.set(def.id, def);
      this.refIds.set(def.logicalId, def.id);
      this.triggers.set(def.logicalId, (t.schema?.dbTriggers ?? []).filter((x) => x.enabled !== false && x.invokeToolActionConfig));
    }
    for (const s of res.secretRefs ?? []) {
      this.secretNames.add(String(s.name));
      this.secretNameByLogicalId.set(String(s.logicalId), String(s.name));
    }
    for (const k of res.appKeys ?? []) {
      this.secretNames.add(String(k.secretName));
      this.sealedByDeploy.add(String(k.secretName));
      this.secretNameByLogicalId.set(String(k.logicalId), String(k.secretName));
    }
    for (const a of res.agents ?? []) {
      const toolRefs = a.toolRefs ?? (a.agent?.tools ?? []).map((t) => t?.toolId).filter((x) => typeof x === "string");
      const agent = { logicalId: String(a.logicalId), id: fakeId("ag", String(a.logicalId)), name: String(a.agent?.name ?? a.name ?? a.logicalId), settings: a.agent ?? {}, toolRefs };
      this.agents.set(agent.logicalId, agent);
      this.agentsById.set(agent.id, agent);
      this.refIds.set(agent.logicalId, agent.id);
    }
    for (const k of ["managers", "scheduledEvents", "webhooks", "mcpServers", "externalConnectors", "workQueues"]) {
      for (const r of res[k] ?? []) this.refIds.set(String(r.logicalId), fakeId("rs", String(r.logicalId)));
    }
    this.apps = input.manifest.apps ?? [];
    for (const a of this.apps) this.refIds.set(String(a.logicalId), fakeId("ap", String(a.logicalId)));
    for (const t of res.tools ?? []) this.refIds.set(String(t.logicalId), fakeId("tl", String(t.logicalId)));
    for (const t of res.tools ?? []) this.addTool(t);
    this.loadRoles();
    this.baseline = this.store.dump();
  }
  input;
  host;
  store;
  toolsByLogicalId = /* @__PURE__ */ new Map();
  toolsById = /* @__PURE__ */ new Map();
  agents = /* @__PURE__ */ new Map();
  agentsById = /* @__PURE__ */ new Map();
  tablesById = /* @__PURE__ */ new Map();
  roles = /* @__PURE__ */ new Map();
  /** The project's teams by logicalId (`permissions.teams`). */
  teams = /* @__PURE__ */ new Map();
  secretNames = /* @__PURE__ */ new Set();
  sealedByDeploy = /* @__PURE__ */ new Set();
  apps;
  policies = /* @__PURE__ */ new Map();
  refIds = /* @__PURE__ */ new Map();
  secretNameByLogicalId = /* @__PURE__ */ new Map();
  secrets;
  timeLimitMs;
  lenient;
  agentRunner;
  /** The fake Bank accounts and Payments connectors (`bank.*`, `payments.*` and their app routes). */
  bank;
  stubs = [];
  callLog = [];
  unstubbed = [];
  clockMs;
  baseline;
  seq = 0;
  /** The identity `run` uses when a call names none. */
  defaultAs = null;
  /** Who table triggers run as: the deploying user on the platform. Default the table owner. */
  triggerAs = null;
  triggers = /* @__PURE__ */ new Map();
  events = [];
  /** Text that couldn't be resolved at load: bad `{{ref:...}}` and the like. */
  problems = [];
  /** The variable values a deploy would use: each declared default, then the stage's values. */
  variableValues() {
    const out = {};
    const declared = this.input.manifest.variables ?? {};
    for (const [name, v] of Object.entries(declared)) {
      if (v && typeof v === "object" && v.defaultValue !== void 0 && v.defaultValue !== null) out[name] = v.defaultValue;
    }
    return { ...out, ...this.input.variables ?? {} };
  }
  /** The first stage in autessa.stages.yaml, or null. */
  firstStage() {
    return this.input.stages?.[0] ?? null;
  }
  /** Fills in `{{ref:...}}`, `{{secret:...}}` and `{{name}}`, as a deploy does. */
  resolveText(text, where) {
    const vars = this.input.variables ?? {};
    const declared = this.input.manifest.variables ?? {};
    return text.replace(REF_TOKEN, (m, name) => {
      const id = this.refIds.get(name);
      if (!id) this.problems.push(`${where} names {{ref:${name}}}, which is not in the project.`);
      return id ?? m;
    }).replace(SECRET_TOKEN, (m, name) => {
      const secret = this.secretNameByLogicalId.get(name);
      if (!secret) this.problems.push(`${where} names {{secret:${name}}}, which is not a SecretRef in the project.`);
      return secret ?? m;
    }).replace(VAR_TOKEN, (m, name) => {
      if (ROW_PLACEHOLDER.test(name)) return m;
      if (name in vars) return String(vars[name]);
      const d = declared[name]?.defaultValue;
      return d !== void 0 && d !== null ? String(d) : m;
    });
  }
  addTool(raw) {
    const logicalId = String(raw.logicalId);
    const def = raw.tool ?? {};
    const toolConfig = def.toolConfig ?? {};
    const where = `Tool "${logicalId}"`;
    const config = mapStrings(toolConfig.config ?? {}, (s) => this.resolveText(s, where));
    const hash = raw.source?.hash;
    let script;
    if (hash !== void 0) {
      const text = this.input.sources[hash];
      if (text === void 0) this.problems.push(`${where}: its source file is missing.`);
      else script = this.resolveText(text, where);
    } else if (typeof config.script === "string") {
      script = config.script;
    }
    const tool = {
      logicalId,
      name: String(def.name ?? logicalId),
      id: this.refIds.get(logicalId),
      toolType: String(toolConfig.toolType ?? (script !== void 0 ? "AUTESSA_SCRIPT" : "")),
      config,
      description: String(def.description ?? ""),
      inputSchema: inputSchemaOf(def),
      ...script !== void 0 ? { script } : {}
    };
    this.toolsByLogicalId.set(logicalId, tool);
    this.toolsById.set(tool.id, tool);
  }
  loadRoles() {
    const p = this.input.manifest.permissions ?? {};
    for (const t of p.teams ?? []) this.teams.set(String(t.logicalId), t);
    for (const r of p.roles ?? []) {
      this.roles.set(String(r.logicalId), r);
      this.policies.set(String(r.logicalId), /* @__PURE__ */ new Map());
    }
    const rule = (c) => ({
      columnName: String(c.columnName),
      // No visibility: plain columns read as they are, masked ones stay masked (as on the platform).
      ...c.visibility ? { visibility: String(c.visibility).toUpperCase() } : {},
      ...c.maskStrategy ? { maskStrategy: String(c.maskStrategy) } : {},
      writable: c.writable !== false
    });
    const put = (role, spec) => {
      const list = this.policies.get(role);
      if (!list) {
        this.problems.push(`rowLevelSecurity names role "${role}", which is not in permissions.roles.`);
        return;
      }
      const where = `Role "${role}" on table "${spec.table}"`;
      list.set(String(spec.table), {
        table: String(spec.table),
        rowPredicate: normalizePredicate(spec.rowPredicate, where),
        columnRules: (spec.columnRules ?? []).map(rule),
        writeCheck: String(spec.writeCheck ?? "NONE").toUpperCase(),
        writePredicate: normalizePredicate(spec.writePredicate, where)
      });
    };
    for (const r of p.roles ?? []) for (const tp of r.tablePolicies ?? []) put(String(r.logicalId), tp);
    for (const rls of p.rowLevelSecurity ?? []) put(String(rls.role), rls);
    const squash = (s) => s.replace(/[-_]/g, "").toUpperCase();
    for (const r of p.roles ?? []) {
      const role = String(r.logicalId);
      const writable = /* @__PURE__ */ new Map();
      for (const raw of r.permissions ?? []) {
        const perm = String(raw).trim().toUpperCase();
        const write = perm.endsWith("_WRITE");
        const name = perm.slice(0, perm.length - (write ? 6 : 5));
        for (const t of this.store.tables.values()) {
          if (name === "TABLE" || squash(t.logicalId) === squash(name)) writable.set(t.logicalId, write || writable.get(t.logicalId) === true);
        }
      }
      const list = this.policies.get(role);
      for (const [table, write] of writable) {
        if (list.has(table)) continue;
        const t = this.store.tables.get(table);
        list.set(table, {
          table,
          rowPredicate: null,
          columnRules: write ? [] : t.columns.map((c) => ({ columnName: c.name, writable: false })),
          writeCheck: "NONE",
          writePredicate: null
        });
      }
    }
  }
  // ---------------------------------------------------------------- Test setup
  table(name) {
    const t = this.store.tables.get(name) ?? [...this.store.tables.values()].find((x) => x.name === name);
    if (!t) throw new Error(`No table "${name}" in this project. Tables: ${[...this.store.tables.keys()].join(", ") || "none"}.`);
    return t;
  }
  seed(table, rows) {
    const t = this.table(table);
    return rows.map((r) => plainRow(this.store.seed(t, r)));
  }
  rows(table, where = {}) {
    const t = this.table(table);
    const keys = Object.keys(where ?? {});
    return this.store.rows(t).filter((r) => keys.every((k) => String(k === "id" ? r.id : r.values[k]) === String(where[k]))).map(plainRow);
  }
  stub(s) {
    const problem = s.kind === "sdk" ? sdkStubProblem(s.when?.path) : null;
    if (problem) throw new Error(problem);
    this.stubs.push(s);
  }
  clearStubs() {
    this.stubs = [];
  }
  calls(kind) {
    return kind ? this.callLog.filter((c) => c.kind === kind) : [...this.callLog];
  }
  clearCalls() {
    this.callLog = [];
    this.unstubbed = [];
  }
  now() {
    return this.clockMs;
  }
  isoNow() {
    return new Date(this.clockMs).toISOString();
  }
  setClock(iso) {
    const ms = typeof iso === "number" ? iso : Date.parse(iso);
    if (Number.isNaN(ms)) throw new Error(`Not a time: ${iso}. Use an ISO 8601 time such as 2026-03-01T12:00:00Z.`);
    this.clockMs = ms;
  }
  advance(by) {
    this.clockMs += typeof by === "number" ? by : parseDuration(by);
  }
  /** Marks now as the point `changes()` compares against. */
  snapshot() {
    this.baseline = this.store.dump();
  }
  changes() {
    return this.diff(this.baseline.rows, this.store.dump().rows);
  }
  diff(before, after) {
    const out = {};
    for (const table of Object.keys(after)) {
      const was = new Map((before[table] ?? []).map((r) => [r.id, r]));
      const c = { inserted: [], updated: [], deleted: [] };
      for (const r of after[table]) {
        const prior = was.get(r.id);
        was.delete(r.id);
        if (!prior) c.inserted.push(plainRow(r));
        else if (JSON.stringify(prior.values) !== JSON.stringify(r.values)) c.updated.push({ id: r.id, before: plainRow(prior), after: plainRow(r) });
      }
      for (const r of was.values()) c.deleted.push(plainRow(r));
      if (c.inserted.length || c.updated.length || c.deleted.length) out[table] = c;
    }
    return out;
  }
  /** Empty tables, no stubs or calls, the default clock. */
  reset() {
    this.store.restore({ rows: {}, nextId: 1 });
    this.baseline = this.store.dump();
    this.stubs = [];
    this.events = [];
    this.clearCalls();
    this.clockMs = Date.parse(DEFAULT_CLOCK);
    this.seq = 0;
    this.agentRunner.reset();
    this.bank.load(null);
  }
  /** Sets the fake bank connections and who they are shared with (a test file's `bank`). Null: no connections. */
  setBank(fixture) {
    this.bank.load(fixture);
  }
  // ---------------------------------------------------------------- Identity
  identityOf(as) {
    const given = as === void 0 ? this.defaultAs : as;
    const none = { kind: "OWNER", roles: [], id: "owner", email: "owner@example.test", teams: [], companyRoles: [], appUserId: null, isAppUser: false };
    if (given === null || given === void 0) return none;
    const spec = typeof given === "string" ? { role: given } : given;
    if (spec.anonymous) return { ...none, kind: "ANONYMOUS", id: null, email: null };
    if (spec.system) return { ...none, kind: "SYSTEM", id: null, email: null };
    const named = spec.roles ?? (spec.role ? [spec.role] : []);
    for (const r of named) {
      if (!this.roles.has(r)) throw new Error(`No role "${r}" in this project. Roles: ${[...this.roles.keys()].join(", ") || "none"}.`);
    }
    const byDirectory = this.directoryTeams(spec.user?.department, spec.user?.title);
    const teams = [.../* @__PURE__ */ new Set([...(spec.teams ?? []).map((t) => String(this.teams.get(t)?.name ?? t)), ...byDirectory.members, ...byDirectory.leads])];
    const roles = [...named, ...this.rolesOfTeams(teams).filter((r) => !named.includes(r))];
    const label = (roles[0] ?? "member").toLowerCase();
    return {
      kind: "USER",
      roles,
      id: spec.user?.id ?? `user-${label}`,
      email: spec.user?.email ?? `${label}@example.test`,
      teams,
      ...byDirectory.leads.length ? { leadOf: byDirectory.leads } : {},
      companyRoles: spec.companyRoles ?? [],
      appUserId: spec.appUserId ?? null,
      isAppUser: spec.appUserEmail !== void 0
    };
  }
  /**
   * The project teams (by name) whose directory rule matches a person with this department and job title: a side
   * matches when the department is in its departments OR the title is in its titles, exact, ignoring case and
   * surrounding spaces.
   */
  directoryTeams(department, title) {
    const fold = (v) => typeof v === "string" ? v.trim().toLowerCase() : "";
    const dept = fold(department);
    const job = fold(title);
    const has = (list, v) => !!v && Array.isArray(list) && list.some((x) => fold(x) === v);
    const matches2 = (side) => !!side && (has(side.departments, dept) || has(side.titles, job));
    const out = { members: [], leads: [] };
    if (!dept && !job) return out;
    for (const t of this.teams.values()) {
      const name = String(t.name ?? t.logicalId);
      if (matches2(t.directory?.members)) out.members.push(name);
      if (matches2(t.directory?.leads)) out.leads.push(name);
    }
    return out;
  }
  /** The project roles with a `TEAM` assignment naming one of these teams. */
  rolesOfTeams(teams) {
    if (!teams.length) return [];
    const names = new Set(teams.map((t) => t.trim().toLowerCase()));
    const out = [];
    for (const [id, r] of this.roles) {
      const assigned = (r.assignments ?? []).some((a) => String(a?.type ?? "").toUpperCase() === "TEAM" && names.has(String(a.name ?? "").trim().toLowerCase()));
      if (assigned) out.push(id);
    }
    return out;
  }
  accessFor(identity, table) {
    const list = [];
    for (const r of identity.roles) {
      const p = this.policies.get(r)?.get(table.logicalId);
      if (p) list.push(p);
    }
    return resolveAccess(identity, list);
  }
  // ---------------------------------------------------------------- Running
  tool(name) {
    const t = this.toolsByLogicalId.get(name) ?? [...this.toolsByLogicalId.values()].find((x) => x.name === name);
    if (!t) throw new Error(`No tool "${name}" in this project. Tools: ${[...this.toolsByLogicalId.keys()].join(", ") || "none"}.`);
    return t;
  }
  agent(name) {
    const a = this.agents.get(name) ?? this.agentsById.get(name) ?? [...this.agents.values()].find((x) => x.name === name);
    if (!a) throw new Error(`No agent "${name}" in this project. Agents: ${[...this.agents.keys()].join(", ") || "none"}.`);
    return a;
  }
  /** @internal Records a call made outside a tool (by an agent run). */
  recordCall(kind, detail) {
    this.record(null, kind, detail);
  }
  /** @internal The reply of the newest matching stub. */
  stubReply(kind, request) {
    const s = this.findStub(kind, request);
    return s ? { found: true, reply: this.replyOf(s, request) } : { found: false, reply: null };
  }
  /** @internal */
  noteUnstubbed(what) {
    this.missing(what);
  }
  /** @internal The host's synchronous model turn, if it has one. */
  hostModelTurn() {
    const h = this.host;
    if (!h.modelTurn) return void 0;
    return (request) => JSON.parse(h.modelTurn(JSON.stringify(request)));
  }
  /** Starts an agent turn. In `autessa` mode, POST the step's `modelTurn` and pass the answer to `agentStep`. */
  agentStart(agent, message, opts = {}) {
    return this.agentRunner.start(agent, message, opts);
  }
  agentStep(conversationId, answer) {
    return this.agentRunner.step(conversationId, answer);
  }
  /** Sends one message to an agent and runs the whole turn, like `run` does for a tool. */
  runAgent(name, message, opts = {}, modelTurn) {
    const before = this.store.dump();
    const firstCall = this.callLog.length;
    const firstUnstubbed = this.unstubbed.length;
    const s = this.agentRunner.chat(name, message, opts, modelTurn);
    const logs = [...s.logs];
    this.drainTriggers(logs);
    return {
      ok: s.error === null,
      response: s.reply,
      json: parseJson(s.reply),
      error: s.error,
      errorCategory: s.errorCategory,
      logs,
      calls: this.callLog.slice(firstCall),
      changes: this.diff(before.rows, this.store.dump().rows),
      unstubbed: this.unstubbed.slice(firstUnstubbed),
      reply: s.reply,
      blocked: s.blocked,
      stopReason: s.stopReason,
      toolCalls: s.toolCalls,
      conversationId: s.conversationId
    };
  }
  /** Runs one tool the way an API caller would: inputs arrive as strings. */
  run(name, inputs = {}, opts = {}) {
    const tool = this.tool(name);
    const identity = this.identityOf(opts.as);
    const before = this.store.dump();
    const firstCall = this.callLog.length;
    const firstUnstubbed = this.unstubbed.length;
    const logs = [];
    const outcome = this.execute(tool, this.platformVars(tool, identity, opts), inputs ?? {}, identity, logs, 0);
    this.drainTriggers(logs);
    const parsed = outcome.response === null ? null : parseJson(outcome.response);
    return {
      ok: outcome.error === null,
      response: outcome.response,
      json: parsed,
      error: outcome.error,
      errorCategory: outcome.errorCategory,
      logs,
      calls: this.callLog.slice(firstCall),
      changes: this.diff(before.rows, this.store.dump().rows),
      unstubbed: this.unstubbed.slice(firstUnstubbed)
    };
  }
  /** Row triggers run after the tool that wrote the row, in order. */
  drainTriggers(logs) {
    for (let guard = 0; this.events.length && guard < 1e3; guard++) {
      const e = this.events.shift();
      for (const t of this.triggers.get(e.table.logicalId) ?? []) {
        if (!triggerMatches(t.condition, e.event, e.row, e.before)) continue;
        const request = t.invokeToolActionConfig.toolExecutionRequest ?? {};
        const tool = this.toolsByLogicalId.get(String(request.toolId));
        if (!tool) continue;
        const rowVars = {};
        for (const k of Object.keys(e.row)) if (e.row[k] !== null && e.row[k] !== void 0) rowVars[k] = String(e.row[k]);
        const inputs = this.fill(request.variables ?? {}, rowVars, {});
        const identity = this.identityOf(this.triggerAs);
        this.callLog.push({ kind: "trigger", by: null, trigger: String(t.triggerName ?? ""), tool: tool.logicalId, inputs });
        const out = this.execute(tool, this.platformVars(tool, identity, { as: this.triggerAs }), inputs, identity, logs, 0);
        if (out.error) logs.push(`[TRIGGER] ${String(t.triggerName ?? tool.logicalId)} failed: ${out.error}`);
      }
    }
  }
  platformVars(tool, identity, opts) {
    const given = opts.as === void 0 ? this.defaultAs : opts.as;
    const appUser = given && typeof given === "object" ? given.appUserEmail : void 0;
    return {
      AUTESSA_COMPANY_ID: COMPANY_ID,
      AUTESSA_TOOL_NAME: tool.name,
      AUTESSA_RUN_ID: `run-${++this.seq}`,
      ...identity.id ? { AUTESSA_ACTING_USER_ID: identity.id, AUTESSA_ACTING_USER_TYPE: "PLATFORM_USER" } : {},
      ...appUser ? { appUserEmail: appUser } : {},
      ...opts.environment ?? {}
    };
  }
  /** Runs a tool of any type. `inherited` are the caller's variables, which a nested tool also sees. */
  execute(tool, inherited, inputs, identity, logs, depth) {
    const vars = { ...inherited };
    const raw = {};
    for (const k of Object.keys(inputs)) {
      if (k === "appUserEmail") continue;
      const v = inputs[k];
      raw[k] = v;
      if (v === void 0 || v === null && depth === 0) continue;
      vars[k] = v === null ? "" : typeof v === "object" ? JSON.stringify(v) : String(v);
    }
    vars["AUTESSA_TOOL_NAME"] = tool.name;
    this.clockMs += 1;
    const replaced = this.findStub("tool", { tool: tool.logicalId, inputs: clone(raw) });
    if (replaced) {
      const reply = this.replyOf(replaced, { tool: tool.logicalId, inputs: clone(raw) });
      return { response: typeof reply === "string" ? reply : JSON.stringify(reply), result: reply, error: null, errorCategory: null };
    }
    if (tool.toolType === "AUTESSA_SCRIPT" && tool.script !== void 0) return this.runScript(tool, vars, raw, identity, logs, depth);
    const result = this.native(tool, vars, raw, identity);
    return { response: typeof result === "string" ? result : JSON.stringify(result), result, error: null, errorCategory: null };
  }
  runScript(tool, vars, raw, identity, logs, depth) {
    const frame = {
      tool,
      vars,
      raw,
      identity,
      logs,
      response: null,
      sleptMs: 0,
      timedOut: false,
      handles: /* @__PURE__ */ new Map(),
      usedSecrets: /* @__PURE__ */ new Set(),
      lastInvocationId: null,
      depth
    };
    const bridge = (op, json) => {
      try {
        const value = this.dispatch(frame, op, JSON.parse(json));
        return JSON.stringify({ value: value === void 0 ? null : value });
      } catch (e) {
        const err = e;
        return JSON.stringify({ thrown: { name: e instanceof ScriptThrow ? e.errorName : "Error", message: err?.message ?? String(e) } });
      }
    };
    const config = JSON.stringify({ variables: vars, seed: this.clockMs % 2147483647 + this.seq });
    const out = JSON.parse(this.host.runScript(PRELUDE, wrapScript(tool.script), `${tool.logicalId}.as`, config, this.timeLimitMs, bridge));
    if (out.ok && !frame.timedOut) return { response: frame.response, result: frame.response, error: null, errorCategory: null };
    if (out.timedOut || frame.timedOut) {
      const seconds = Math.round(this.timeLimitMs / 1e3);
      const error2 = `Script exceeded its wall-clock time limit of ${seconds} second${seconds === 1 ? "" : "s"} and was aborted.`;
      logs.push(`[SCRIPT_TIMEOUT] ${error2}`);
      return { response: null, result: error2, error: error2, errorCategory: "SCRIPT_TIMEOUT" };
    }
    const name = String(out.name ?? "Error");
    const error = out.message ? `${name}: ${String(out.message)}` : name;
    const category = out.syntax || name === "SyntaxError" ? "JS_SYNTAX_ERROR" : name === "ReferenceError" ? "JS_REFERENCE_ERROR" : name === "TypeError" ? "JS_TYPE_ERROR" : "UNKNOWN_ERROR";
    if (category !== "UNKNOWN_ERROR") logs.push(`[${category}] ${error}`);
    return { response: null, result: error, error, errorCategory: category };
  }
  timestamp() {
    return this.isoNow().replace("T", " ").replace("Z", "");
  }
  record(frame, kind, detail) {
    this.callLog.push({ kind, by: frame ? frame.tool.logicalId : null, ...detail });
  }
  dispatch(f, op, a) {
    switch (op) {
      case "clock.now":
        return this.clockMs;
      case "console":
        f.logs.push(`[${this.timestamp()}] [${a[0]}] ${a[1]}`);
        return null;
      case "print":
        f.logs.push(`[OUTPUT] ${a}`);
        return null;
      case "response":
        f.response = a;
        return null;
      case "wait":
        return this.sleep(f, Number(a));
      case "tools.invokeById":
        return this.invokeById(f, a[0], a[1]);
      case "tools.invokeAll":
        return this.invokeAll(f, a);
      case "tools.lastInvocationId":
        return f.lastInvocationId;
      case "agents.invoke":
        return JSON.stringify(this.invokeAgent(f, a[0], a[1], a[2], a[3]));
      case "agents.invokeAll": {
        const runs = typeof a === "string" ? JSON.parse(a) : a;
        return JSON.stringify(runs.map((r) => this.invokeAgent(f, r.agentId, r.message ?? r.userMessage, null, null)));
      }
      case "llm.invoke":
        return JSON.stringify(this.llm(f, String(a[0] ?? ""), String(a[1] ?? ""), a[2]));
      case "api":
        return JSON.stringify(this.http(f, a[0], a[1], a[2]));
      case "secrets.ref":
        return this.secretRef(f, a[0], a[1]);
      case "secrets.verifyHmac": {
        const opts = a[3] ?? {};
        const signature = this.host.hmac(String(opts.algorithm ?? "SHA256"), this.secretValue(f, a[0]), String(a[1]), String(opts.encoding ?? "HEX"));
        return signature.toLowerCase() === String(a[2]).toLowerCase();
      }
      case "secrets.hmac": {
        const opts = a[2] ?? {};
        return this.host.hmac(String(opts.algorithm ?? "SHA256"), this.secretValue(f, a[0]), String(a[1]), String(opts.encoding ?? "HEX"));
      }
      case "secrets.signJwt": {
        const value = this.secretValue(f, a[0]);
        const body = `${this.host.encode(JSON.stringify({ ...a[1] ?? {}, alg: "HS256" }), "BASE64URL")}.${this.host.encode(JSON.stringify(a[2] ?? {}), "BASE64URL")}`;
        return `${body}.${this.host.hmac("SHA256", value, body, "BASE64URL")}`;
      }
      case "crypto.hmac":
        return this.host.hmac(String(a[2]), String(a[0]), String(a[1]), String(a[3]));
      case "crypto.hash":
        return this.host.sha256(String(a[0]), String(a[1]));
      case "crypto.timingSafeEqual":
        return a[0] === null || a[1] === null ? false : this.host.timingSafeEqual(String(a[0]), String(a[1]));
      case "crypto.randomToken": {
        const t = randomTokenArgs(a[0], a[1]);
        return this.host.randomToken(t.length, t.alphabet);
      }
      case "crypto.randomBytes": {
        const b = randomBytesArgs(a[0], a[1]);
        return this.host.randomBytes(b.n, b.encoding);
      }
      case "crypto.randomUUID":
        return this.host.randomUUID();
      case "helper":
        return this.helper(f, a[0], a[1], a[2]);
      case "sdk":
        if (!isSdkMethod(String(a[0]))) throw new ScriptThrow(unknownSdkMessage(String(a[0])), "TypeError");
        return this.sdk(f, a[0], a[1]);
      default:
        throw new Error(`Unknown local runner call ${op}.`);
    }
  }
  sleep(f, ms) {
    f.sleptMs += ms;
    this.clockMs += ms;
    if (f.sleptMs >= this.timeLimitMs) {
      f.timedOut = true;
      throw new ScriptThrow("sleep interrupted");
    }
    return null;
  }
  toolEnvelope(code, message) {
    return JSON.stringify({ error: true, errorCode: code, errorMessage: message });
  }
  invokeById(f, idArg, json) {
    const shown = String(idArg);
    if (idArg === null || idArg === "") return this.toolEnvelope("BAD_TOOL_ID", `Could not resolve tool id '${shown}': toolId is empty`);
    if (typeof idArg === "number" || /^\d+$/.test(shown)) return this.toolEnvelope("BAD_TOOL_ID", `Could not resolve tool id '${shown}': numeric ids are refused. Use {{ref:<logicalId>}}.`);
    const tool = this.toolsById.get(shown);
    if (!tool) {
      if (this.toolsByLogicalId.has(shown)) return this.toolEnvelope("BAD_TOOL_ID", `Could not resolve tool id '${shown}': that is a logical name, and the tenant gives each tool its own id. Use {{ref:${shown}}}.`);
      return this.toolEnvelope("TOOL_NOT_FOUND", `No tool with id ${shown}`);
    }
    if (f.depth + 1 > MAX_DEPTH) return this.toolEnvelope("EXECUTION_ERROR", "Tools call each other too deeply.");
    let inputs = {};
    try {
      inputs = json === null || json === void 0 || json === "" ? {} : JSON.parse(json);
    } catch (e) {
      return this.toolEnvelope("EXECUTION_ERROR", e.message);
    }
    const invocationId = `inv-${++this.seq}`;
    f.lastInvocationId = invocationId;
    this.record(f, "tool", { tool: tool.logicalId, inputs: clone(inputs) });
    const out = this.execute(tool, f.vars, inputs, f.identity, f.logs, f.depth + 1);
    if (out.result === null || out.result === void 0) return this.toolEnvelope("NULL_RESULT", "Executor returned no result");
    return this.unwrap(out.result, invocationId);
  }
  /** One `JSON.parse` always works on the result, however the tool produced it. */
  unwrap(result, invocationId) {
    if (typeof result === "string") {
      const t = result.trim();
      if (t.startsWith("{") || t.startsWith("[")) {
        const parsed = parseJson(result);
        if (parsed && !Array.isArray(parsed) && parsed.invocationId === void 0) return JSON.stringify({ ...parsed, invocationId });
        return result;
      }
      return JSON.stringify(result);
    }
    if (result && typeof result === "object" && !Array.isArray(result) && result.invocationId === void 0) return JSON.stringify({ ...result, invocationId });
    return JSON.stringify(result);
  }
  invokeAll(f, a) {
    const list = typeof a === "string" ? JSON.parse(a) : a;
    return JSON.stringify(list.map((e) => {
      const vars = e.variablesJson ?? (e.variables !== void 0 ? JSON.stringify(e.variables) : null);
      return JSON.parse(this.invokeById(f, e.toolId, typeof vars === "string" ? vars : vars === null ? null : JSON.stringify(vars)));
    }));
  }
  // ---------------------------------------------------------------- Stubs
  findStub(kind, request) {
    for (let i = this.stubs.length - 1; i >= 0; i--) {
      const s = this.stubs[i];
      if (s.kind !== kind || s.times !== void 0 && s.times <= 0) continue;
      if (stubMatches(kind, s.when, request)) {
        if (s.times !== void 0) s.times--;
        return s;
      }
    }
    return null;
  }
  replyOf(s, request) {
    if (s.fn) return s.fn(request);
    if (s.callback && this.host.callback) return JSON.parse(this.host.callback(s.callback, JSON.stringify(request)));
    return clone(s.reply);
  }
  missing(what) {
    this.unstubbed.push(what);
  }
  llm(f, system, user, maxTokens) {
    const request = { system, user, maxTokens: maxTokens ?? null };
    this.record(f, "llm", request);
    const s = this.findStub("llm", request);
    if (!s) {
      if (this.lenient) return { success: true, id: "local", content: "(local reply: no model runs here)" };
      this.missing(`llm: ${user.slice(0, 80)}`);
      return { success: false, errorCode: "NOT_STUBBED", errorMessage: "No LLM stub matched this call. Add one with stubs.llm in the test case or harness.llm(...)." };
    }
    const reply = this.replyOf(s, request);
    if (reply && reply.error) return { success: false, errorCode: String(reply.error.code ?? "INVOCATION_ERROR"), errorMessage: String(reply.error.message ?? "stubbed failure") };
    const content = typeof reply === "string" ? reply : reply && reply.content !== void 0 ? reply.content : JSON.stringify(reply);
    return { success: true, id: `local-${++this.seq}`, content: typeof content === "string" ? content : JSON.stringify(content), ...reply?.usage ? { usage: reply.usage } : {} };
  }
  invokeAgent(f, idArg, message, images, promptVariables) {
    const agent = this.agentsById.get(String(idArg));
    if (!agent) {
      const hint = this.agents.has(String(idArg)) ? ` Use {{ref:${String(idArg)}}}.` : "";
      return { success: false, error: `No agent with id ${String(idArg)}.${hint}`, errorKind: "AGENT_NOT_FOUND" };
    }
    const request = { agent: agent.logicalId, message: String(message ?? ""), ...images ? { images } : {}, ...promptVariables ? { promptVariables } : {} };
    this.record(f, "agent", request);
    const s = this.findStub("agent", request);
    if (!s) {
      if (this.lenient) return { success: true, content: `(local reply from ${agent.name}: no model runs here)`, conversationId: `conv-${++this.seq}` };
      this.missing(`agent ${agent.logicalId}: ${request.message.slice(0, 80)}`);
      return { success: false, error: `No agent stub matched ${agent.logicalId}. Add one with stubs.agents in the test case or harness.agent(...).`, errorKind: "NOT_STUBBED" };
    }
    const reply = this.replyOf(s, request);
    if (reply && reply.error) return { success: false, error: String(reply.error.message ?? reply.error), errorKind: String(reply.error.code ?? "AGENT_FAILED") };
    const content = typeof reply === "string" ? reply : reply?.content ?? JSON.stringify(reply);
    return { success: true, content, conversationId: `conv-${++this.seq}` };
  }
  secretValue(f, name) {
    const n = String(name);
    if (!this.secretNames.has(n)) throw new ScriptThrow(`SECRET_USE_DENIED: "${n}" is not a SecretRef in this project.`);
    const value = this.secrets[n];
    if (value === void 0) {
      if (this.lenient || this.sealedByDeploy.has(n)) return "local-placeholder-secret";
      throw new ScriptThrow(`SECRET_USE_DENIED: no value for "${n}". Add it to .env.test.`);
    }
    f.usedSecrets.add(n);
    return value;
  }
  secretRef(f, name, opts) {
    this.secretValue(f, name);
    const handle = `[[autessa-secret:${f.handles.size + 1}-${++this.seq}]]`;
    f.handles.set(handle, { name: String(name), encoding: String(opts?.encoding ?? "raw"), username: opts?.username ?? null });
    return handle;
  }
  secretForm(h) {
    const value = this.secrets[h.name] ?? "local-placeholder-secret";
    if (h.encoding !== "basic") return value;
    return this.host.encode(h.username !== null ? `${h.username}:${value}` : `${value}:`, "BASE64");
  }
  fillSecrets(f, text) {
    let sent = text;
    let shown = text;
    if (f) {
      for (const [handle, h] of f.handles) {
        sent = sent.split(handle).join(this.secretForm(h));
        shown = shown.split(handle).join(`[secret:${h.name}]`);
      }
    }
    return { sent, shown };
  }
  http(f, method, requestJson, bodyArg) {
    const fail = (code, message) => ({ error: true, errorCode: code, errorMessage: message, statusCode: -1, body: "", headers: {} });
    let req;
    try {
      req = typeof requestJson === "string" ? JSON.parse(requestJson) : requestJson;
    } catch (e) {
      return fail("UNKNOWN_ERROR", e.message);
    }
    const endpoint = String(req?.endpoint ?? "");
    const parsed = hostOf(endpoint);
    if (!parsed || parsed.scheme !== "http" && parsed.scheme !== "https" || isPrivateHost(parsed.host)) {
      return fail("SSRF_BLOCKED", "Requests to private addresses are not allowed");
    }
    const bodyValue = bodyArg ?? req.body;
    const body = bodyValue === void 0 || bodyValue === null ? null : typeof bodyValue === "string" ? bodyValue : JSON.stringify(bodyValue);
    const allText = `${endpoint}${JSON.stringify(req.headers ?? {})}${body ?? ""}`;
    const usesSecret = f !== null && [...f.handles.keys()].some((h) => allText.includes(h));
    if (usesSecret && (parsed.scheme !== "https" || [...f.handles.keys()].some((h) => hostOf(endpoint)?.host.includes(h.toLowerCase())))) {
      return fail("SECRET_HOST_NOT_ALLOWED", "A secret can only be sent over https, and never in the hostname.");
    }
    const url = this.fillSecrets(f, endpoint);
    const headersOut = {};
    const headersSent = {};
    for (const k of Object.keys(req.headers ?? {})) {
      const v = this.fillSecrets(f, String(req.headers[k]));
      headersOut[k] = v.shown;
      headersSent[k] = v.sent;
    }
    const bodyText = body === null ? null : this.fillSecrets(f, body);
    const request = { method, url: url.shown, headers: headersOut, body: bodyText?.shown ?? null };
    this.record(f, "http", request);
    const matched = this.findStub("http", { ...request, sentUrl: url.sent });
    if (!matched) {
      if (this.lenient) return { statusCode: 200, body: "{}", headers: { "content-type": "application/json" } };
      this.missing(`http: ${method} ${url.shown}`);
      return fail("IO_ERROR", `No HTTP stub matched ${method} ${url.shown}. Local tests never reach the network; add one with stubs.http or harness.http(...).`);
    }
    const reply = this.replyOf(matched, { ...request, sentHeaders: headersSent, sentBody: bodyText?.sent ?? null });
    if (reply && reply.error) return fail(String(reply.error.code ?? "IO_ERROR"), String(reply.error.message ?? "stubbed failure"));
    const status = Number(reply?.status ?? reply?.statusCode ?? 200);
    const bodyOut = reply?.body === void 0 ? "" : typeof reply.body === "string" ? reply.body : JSON.stringify(reply.body);
    const headers = reply?.headers ?? {};
    return { statusCode: status, body: this.redact(f, bodyOut), headers: mapStrings(headers, (s) => this.redact(f, s)) };
  }
  /** A service that echoes a secret back can't leak it into the script. */
  redact(f, text) {
    if (!f) return text;
    let out = text;
    for (const n of f.usedSecrets) {
      const v = this.secrets[n];
      if (v === void 0 || v.length < 4) continue;
      for (const form of [v, this.host.encode(v, "BASE64"), this.host.encode(v, "BASE64URL")]) out = out.split(form).join("[redacted secret]");
    }
    return out;
  }
  helper(f, name, method, args2) {
    const path = `${name}.${method}`;
    if (path === "db.upsertByExternalId") return this.upsert(f, args2[0], args2[1], args2[2]);
    this.record(f, "helper", { path, args: clone(args2) });
    if (name === "metrics" && (method === "count" || method === "gauge")) return this.metric(f, method, args2);
    if (name === "metrics") return null;
    const s = this.findStub("helper", { path, args: args2 });
    if (s) return this.replyOf(s, { path, args: args2 });
    if (name === "bank" || name === "payments") {
      if (!FakeBank.has(name, method)) throw new ScriptThrow(`${path} is not a function`, "TypeError");
      return this.bank.script(name, method, args2, this.bankCaller(f.identity));
    }
    if (path === "connector.listConnectors") {
      const listed = this.bank.listConnectors(this.bankCaller(f.identity));
      if (listed !== null) return listed;
    }
    if (name === "connector") {
      this.missing(`helper: ${path}`);
      return JSON.stringify({ error: true, errorCode: "NOT_STUBBED", errorMessage: `No stub for ${path}. Add one with stubs.helpers.` });
    }
    throw new ScriptThrow(`${path} isn't available in local testing. Stub it with stubs.helpers, or test it in a tenant.`);
  }
  /**
   * `metrics.count` and `metrics.gauge`, as on the platform: true for a metric the project declares, of the right kind;
   * otherwise false, never thrown, with the reason noted once per name in the run's log.
   */
  metric(f, method, args2) {
    const name = String(args2[0] ?? "");
    const declared = (this.input.manifest.resources?.metrics ?? []).find((m) => String(m.name ?? m.logicalId) === name);
    const gauge = method === "gauge";
    const given = gauge ? args2[args2.length === 2 ? 1 : 2] : args2[2];
    const value = given === void 0 || given === null ? gauge ? NaN : 1 : Number(given);
    const kind = String(declared?.kind ?? "COUNT");
    let why = null;
    if (!Number.isFinite(value) || value < 0 || value > 1e12) why = "the number must be from 0 to 1000000000000.";
    else if (!declared) why = `"${name}" isn't one of this project's metrics. Declare it in the project's metrics and deploy.`;
    else if (kind === "GAUGE" !== gauge) why = `"${name}" is a ${kind} metric: use metrics.${kind === "GAUGE" ? "gauge" : "count"}.`;
    if (why === null) return true;
    const note = `metrics: "${name}" was not kept: ${why}`;
    if (!f.logs.includes(note)) f.logs.push(note);
    return false;
  }
  tableById(id) {
    const key = String(id);
    return this.tablesById.get(key) ?? this.store.tables.get(key) ?? null;
  }
  upsert(f, tableId, key, rowsJson) {
    const t = this.tableById(tableId);
    if (!t) return JSON.stringify({ error: true, errorCode: "TABLE_NOT_FOUND", errorMessage: `No table with id ${String(tableId)}.` });
    const access = this.accessFor(f.identity, t);
    const rows = typeof rowsJson === "string" ? JSON.parse(rowsJson) : rowsJson;
    let inserted = 0;
    let updated = 0;
    try {
      for (const cells of rows) {
        const want = cellValue(cells[key]);
        const existing = this.store.scope(t, access).find((r) => String(r.values[key]) === String(want));
        if (existing) {
          this.store.update(t, existing.id, cells, access);
          updated++;
        } else {
          this.store.insert(t, cells, access);
          inserted++;
        }
      }
    } catch (e) {
      if (e instanceof DbError) return JSON.stringify({ error: true, errorCode: e.code, errorMessage: e.message });
      throw e;
    }
    return JSON.stringify({ inserted, updated });
  }
  sdk(f, path, body) {
    this.record(f, "sdk", { path, body: clone(body) });
    const s = this.findStub("sdk", { path, body });
    if (s) {
      const reply = this.replyOf(s, { path, body });
      if (reply && reply.errors) return { ok: false, errors: reply.errors };
      return { ok: true, status: 200, data: reply };
    }
    if (path === "user.role") {
      const i = f.identity;
      if (i.isAppUser || !i.email) return { ok: false, errorCode: "SDK_IDENTITY_UNAVAILABLE", errors: ["This run has no signed-in member."] };
      return { ok: true, status: 200, data: { user: { id: i.id, email: i.email }, roles: i.companyRoles } };
    }
    const data = this.sdkTable(f, path, body) ?? this.sdkShares(f, path, body);
    if (data !== void 0) return data;
    const bank = /^poweruser\.((?:connectors\.bank|payments\.transfers)\..+)$/.exec(path);
    if (bank) {
      const r = this.bank.appCall(bank[1].split(".").join("/"), body, this.bankCaller(f.identity));
      if (r) return r.status === 200 ? { ok: true, status: 200, data: r.body } : { ok: false, status: r.status, errors: r.body.errors, body: r.body };
    }
    if (this.lenient) return { ok: true, status: 200, data: {} };
    this.missing(`sdk: ${path}`);
    return { ok: false, errors: [`No stub for autessa.${path}. Add one with stubs.sdk.`] };
  }
  /**
   * `autessa.autessadb.shares.*` against the in-memory shares, with the platform's rules: table admins (here, the owner),
   * people whose role sees every row and editors of the rows may share; anyone may drop their own share; the last editor
   * stays.
   */
  sdkShares(f, path, body) {
    const m = /^autessadb\.shares\.(share|list|unshare)$/.exec(path);
    if (!m) return void 0;
    const t = this.tableById(body?.tableId);
    if (!t) return { ok: false, status: 404, errors: [`No table with id ${String(body?.tableId)}.`] };
    if (!t.rowShares) return { ok: false, status: 400, errors: ["Row sharing isn't turned on for this table."] };
    const i = f.identity;
    const access = this.accessFor(i, t);
    const keys = i.kind === "USER" && !i.isAppUser && i.id ? shareKeysOf(i) : [];
    if (!access.exempt && !keys.length) return { ok: false, status: 403, errors: ["Only a person at the company can share rows."] };
    const store = this.store;
    const live = (s) => s.kind === "GROUP" ? s.group === t.rowShares.group : s.table === t.logicalId;
    let target;
    if (m[1] === "unshare") {
      const share = store.shares.find((x) => x.id === String(body?.shareId) && live(x));
      if (!share) return { ok: false, status: 404, errors: ["Not found, or you don't have access to it."] };
      target = share.kind === "GROUP" ? { kind: "GROUP", key: share.key } : { kind: "ROW", rowId: share.rowId };
    } else if ((body?.rowId === void 0 || body?.rowId === null) === !body?.groupKey) {
      return { ok: false, status: 400, errors: ["Name either one row (rowId) or one share group (groupKey)."] };
    } else {
      target = body.groupKey ? { kind: "GROUP", key: String(body.groupKey) } : { kind: "ROW", rowId: body.rowId };
    }
    const of = (x) => store.shares.filter((s) => s.kind === x.kind && live(s) && (x.kind === "GROUP" ? s.key === x.key : String(s.rowId) === String(x.rowId)));
    const shares = of(target);
    const holds = shares.some((s) => keys.includes(s.principalKey));
    const rowKey = target.kind === "ROW" ? store.groupKeyOf(t, store.rows(t).find((r) => String(r.id) === String(target.rowId)) ?? { id: 0, createdAt: "", updatedAt: "", values: {} }) : null;
    const editor = (list) => list.some((s) => s.role === "EDITOR" && keys.includes(s.principalKey));
    const manager = access.exempt || access.rows === null && !access.denyAll && i.roles.some((r) => this.policies.get(r)?.has(t.logicalId)) || editor(shares) || rowKey !== null && editor(of({ kind: "GROUP", key: rowKey }));
    const view = (s) => ({
      id: s.id,
      targetKind: s.kind,
      rowId: s.rowId,
      shareGroup: s.group,
      groupKey: s.key,
      principalType: s.principalKey.startsWith("T:") ? "TEAM" : s.principalKey.startsWith("C:") ? "COMPANY" : "USER",
      principalKey: s.principalKey,
      role: s.role
    });
    const lastEditor = (s) => s.role === "EDITOR" && !shares.some((x) => x !== s && x.role === "EDITOR");
    if (m[1] === "list") {
      if (!manager && !holds) return { ok: false, status: 404, errors: ["Not found, or you don't have access to it."] };
      return { ok: true, status: 200, data: { shares: shares.map(view) } };
    }
    if (m[1] === "unshare") {
      const share = store.shares.find((x) => x.id === String(body.shareId));
      if (!manager && !keys.includes(share.principalKey)) return { ok: false, status: 404, errors: ["Not found, or you don't have access to it."] };
      if (lastEditor(share)) return { ok: false, status: 409, errors: ["This is the last editor of the shared rows, so it can't be removed. Make someone else an editor first."] };
      store.shares = store.shares.filter((x) => x !== share);
      return { ok: true, status: 200, data: { shares: [] } };
    }
    if (!manager) {
      return holds ? { ok: false, status: 403, errors: ["Only an editor of these rows can share them."] } : { ok: false, status: 404, errors: ["Not found, or you don't have access to it."] };
    }
    const role = String(body.role ?? "VIEWER").toUpperCase();
    if (role !== "VIEWER" && role !== "EDITOR") return { ok: false, status: 400, errors: ["role must be VIEWER or EDITOR"] };
    const saved = [];
    for (const p of body.principals ?? []) {
      const type = String(p?.type ?? "").toUpperCase();
      const key = type === "TEAM" ? `T:${String(p.teamName ?? p.teamId)}` : type === "COMPANY" ? "C:company" : type === "USER" ? `U:${String(p.userId ?? p.email)}` : null;
      if (!key) return { ok: false, status: 400, errors: ["principal type must be USER, TEAM or COMPANY"] };
      const existing = shares.find((s) => s.principalKey === key);
      if (existing) {
        if (role !== "EDITOR" && lastEditor(existing)) return { ok: false, status: 409, errors: ["This is the last editor of the shared rows, so it can't become a viewer. Make someone else an editor first."] };
        existing.role = role;
        saved.push(existing);
        continue;
      }
      const share = {
        id: `rs_${store.shares.length + 1}`,
        kind: target.kind,
        principalKey: key,
        role,
        ...target.kind === "GROUP" ? { group: t.rowShares.group, key: target.key } : { table: t.logicalId, rowId: target.rowId }
      };
      store.shares.push(share);
      saved.push(share);
    }
    return { ok: true, status: 200, data: { shares: saved.map(view) } };
  }
  /** The `autessa.autessadb.query.*` row calls run against the in-memory tables. */
  sdkTable(f, path, body) {
    const m = /^autessadb\.query\.(query|getData|getSingleRow|insert|update|deleteRow)$/.exec(path);
    if (!m) return void 0;
    const t = this.tableById(body?.tableId);
    if (!t) return { ok: false, status: 404, errors: [`No table with id ${String(body?.tableId)}.`] };
    const access = this.accessFor(f.identity, t);
    try {
      switch (m[1]) {
        case "query":
        case "getData":
          return { ok: true, status: 200, data: this.store.query(t, body, access) };
        case "getSingleRow": {
          const row = this.store.scope(t, access).find((r) => String(r.id) === String(body.rowId));
          return row ? { ok: true, status: 200, data: { row: this.store.wireRow(t, row, access) } } : { ok: false, status: 404, errors: [`Row with ID ${String(body.rowId)} not found`] };
        }
        case "insert":
          return { ok: true, status: 200, data: { insertedId: this.store.insert(t, body.values, access).id } };
        case "update": {
          const u = this.store.update(t, body.rowId, body.values, access);
          return { ok: true, status: 200, data: { updatedId: u.newRow.id, oldRow: this.store.flat(t, u.oldRow, access), newRow: this.store.flat(t, u.newRow, access) } };
        }
        default: {
          const byId = { whereGroups: [{ conditions: [{ columnName: "id", operator: "EQUALS", value: body.rowId }] }] };
          return { ok: true, status: 200, data: { deletedCount: this.store.delete(t, byId, access).length } };
        }
      }
    } catch (e) {
      if (e instanceof DbError) return { ok: false, status: 400, errors: [e.message] };
      throw e;
    }
  }
  // ---------------------------------------------------------------- Native tools
  /** Fills `@@{name}` in a tool's config. An unset lone placeholder means the field wasn't given. */
  fill(config, vars, raw) {
    const one = (v) => {
      if (typeof v === "string") {
        const lone = LONE_VAR.exec(v.trim());
        if (lone) {
          const k = lone[1];
          if (raw[k] !== void 0 && raw[k] !== null && typeof raw[k] === "object") return raw[k];
          if (k in vars) return vars[k];
          return void 0;
        }
        return v.replace(ANY_VAR, (_m, k, d) => vars[k] ?? d ?? "");
      }
      if (Array.isArray(v)) return v.map(one);
      if (v && typeof v === "object") {
        const out = {};
        for (const k of Object.keys(v)) {
          const x = one(v[k]);
          if (x !== void 0) out[k] = x;
        }
        return out;
      }
      return v;
    };
    return one(config);
  }
  native(tool, vars, raw, identity) {
    const cfg = this.fill(tool.config, vars, raw);
    const by = { tool, vars, raw, identity, logs: [], response: null, sleptMs: 0, timedOut: false, handles: /* @__PURE__ */ new Map(), usedSecrets: /* @__PURE__ */ new Set(), lastInvocationId: null, depth: 0 };
    const type = tool.toolType;
    if (type.startsWith("AUTESSADB_")) return this.dbTool(tool, type, cfg, identity);
    if (type === "SEND_SMS") {
      if (!cfg.phoneConfigId || !cfg.toPhoneNumber || !cfg.message) return { success: false, errorCode: "INVALID_CONFIG", errorMessage: "Missing required fields: phoneConfigId, toPhoneNumber and message" };
      const request = { to: String(cfg.toPhoneNumber), message: String(cfg.message) };
      this.record(by, "sms", request);
      const s = this.findStub("sms", request);
      const reply = s ? this.replyOf(s, request) : null;
      if (reply?.error) return { success: false, errorCode: String(reply.error.code ?? "SEND_FAILED"), errorMessage: String(reply.error.message ?? "stubbed failure") };
      return { success: true, messageId: `msg-${++this.seq}`, status: "queued", from: "+15550100", to: request.to, segments: 1, ...reply ?? {} };
    }
    if (type === "SEND_EMAIL") {
      const request = { to: String(cfg.recipientEmail ?? ""), cc: cfg.ccEmails ?? [], subject: String(cfg.subject ?? ""), body: String(cfg.messageBody ?? ""), html: cfg.isHtml === true || cfg.isHtml === "true" };
      this.record(by, "email", request);
      const s = this.findStub("email", request);
      const reply = s ? this.replyOf(s, request) : null;
      if (reply?.error) return { success: false, errorCode: String(reply.error.code ?? "SEND_FAILED"), errorMessage: String(reply.error.message ?? "stubbed failure") };
      return { success: true, ...reply ?? {} };
    }
    if (type === "LLM_CALL") return this.llm(by, "", String(cfg.promptTemplate ?? ""), cfg.maxOutputTokens);
    if (type === "API_CALL") {
      return this.http(by, String(cfg.method ?? "GET").toUpperCase(), { endpoint: cfg.url, headers: cfg.headers, body: cfg.body }, null);
    }
    this.record(by, "tool", { tool: tool.logicalId, type });
    if (this.lenient) return { success: true };
    this.missing(`tool ${tool.logicalId} (${type})`);
    return { error: true, errorCode: "NOT_STUBBED", errorMessage: `Tool ${tool.logicalId} is a ${type || "native"} tool. Stub it with stubs.tools in the test case or harness.tool(...).` };
  }
  emit(table, event, row, before) {
    if (this.triggers.get(table.logicalId)?.length) this.events.push({ table, event, row: plainRow(row), before: before ? plainRow(before) : null });
    return row;
  }
  dbTool(tool, type, cfg, identity) {
    const code = type.replace("AUTESSADB_", "").replace("_TABLE", "");
    const fail = (c, m) => ({ error: true, errorCode: c, errorMessage: m });
    const table = this.tableById(cfg.tableId);
    if (!table) return fail("TABLE_ACCESS_DENIED", `Tool ${tool.logicalId} names table "${String(cfg.tableId ?? "")}", which is not in the project.`);
    const access = this.accessFor(identity, table);
    const list = (v) => typeof v === "string" ? v.trim() === "" ? void 0 : JSON.parse(v) : v;
    const object = (v) => typeof v === "string" && v.trim() !== "" ? JSON.parse(v) : v;
    const snapshot = this.store.dump();
    try {
      switch (type) {
        case "AUTESSADB_QUERY_TABLE":
          return this.store.query(table, { ...cfg, whereGroups: list(cfg.whereGroups), orderBy: list(cfg.orderBy) }, access);
        case "AUTESSADB_INSERT":
          return { insertedId: this.emit(table, "INSERT", this.store.insert(table, object(cfg.values), access), null).id, computationStatus: null };
        case "AUTESSADB_UPDATE": {
          const u = this.store.update(table, cfg.rowId, object(cfg.values), access);
          this.emit(table, "UPDATE", u.newRow, u.oldRow);
          return { updatedId: u.newRow.id, computationStatus: null, oldRow: this.store.flat(table, u.oldRow, access), newRow: this.store.flat(table, u.newRow, access) };
        }
        case "AUTESSADB_DELETE": {
          const groups = list(cfg.whereGroups);
          if (!groups || !groups.length) return fail("MISSING_WHERE_GROUPS", "Delete needs whereGroups.");
          const gone = this.store.delete(table, { whereGroups: groups, groupsLogicalOperator: cfg.groupsLogicalOperator }, access);
          return { tableId: table.id, deletedCount: gone.length, deletedRows: gone.map((r) => this.store.flat(table, r, access)) };
        }
        case "AUTESSADB_BULK_INSERT": {
          const rows = list(cfg.rows) ?? [];
          const results = rows.map((r, inputIndex) => ({ inputIndex, insertedId: this.emit(table, "INSERT", this.store.insert(table, r, access), null).id }));
          return { insertedCount: results.length, computationStatus: null, results };
        }
        case "AUTESSADB_BULK_UPDATE": {
          const rows = list(cfg.rows ?? cfg.updates) ?? [];
          const results = rows.map((r, inputIndex) => ({ inputIndex, updatedId: this.store.update(table, r.rowId ?? r.id, r.values, access).newRow.id }));
          return { updatedCount: results.length, computationStatus: null, results };
        }
        case "AUTESSADB_BULK_DELETE": {
          const ids = list(cfg.rowIds ?? cfg.ids) ?? [];
          const gone = this.store.delete(table, { whereGroups: [{ conditions: [{ columnName: "id", operator: "IN", value: ids }] }] }, access);
          return { deletedCount: gone.length, results: gone.map((r) => ({ rowId: r.id })) };
        }
        default:
          this.missing(`tool ${tool.logicalId} (${type})`);
          return fail("NOT_STUBBED", `Tool ${tool.logicalId} is a ${type} tool, which local tests don't run. Stub it with stubs.tools.`);
      }
    } catch (e) {
      if (type.includes("BULK")) this.store.restore(snapshot);
      if (e instanceof DbError) return fail(`${code}_FAILED`, e.message);
      if (e instanceof SyntaxError) return fail("INVALID_CONFIG", `Failed to build config for tool ${tool.logicalId}: ${e.message}`);
      throw e;
    }
  }
  /** App calls: run a tool for an API caller. Script failures come back as errors on the result. */
  httpTool(toolId, variables, as) {
    const ref = /^\{\{\s*ref:(.+?)\s*\}\}$/.exec(toolId);
    const tool = this.toolsById.get(toolId) ?? this.toolsByLogicalId.get(ref ? ref[1] : toolId);
    if (!tool) return { errors: [`No tool with id ${toolId}.`] };
    const r = this.run(tool.logicalId, variables ?? {}, as === void 0 ? {} : { as });
    if (!r.ok) return { result: r.error, errors: [r.error] };
    return { result: r.response };
  }
  /** An app's agent turn. With `models: 'autessa'` it runs the agent loop on Autessa's models. */
  agentReply(agentId, message, conversationId) {
    const ref = /^\{\{\s*ref:(.+?)\s*\}\}$/.exec(agentId);
    const id = ref ? this.agents.get(ref[1])?.id ?? agentId : this.agents.get(agentId)?.id ?? agentId;
    if (this.input.models !== "autessa") return this.invokeAgent(null, id, message, null, null);
    const agent = this.agentsById.get(id);
    if (!agent) return { success: false, error: `No agent with id ${agentId}.`, errorKind: "AGENT_NOT_FOUND" };
    const s = this.agentRunner.chat(agent.logicalId, message, { models: "autessa", ...conversationId ? { conversationId } : {} });
    if (s.error) return { success: false, error: s.error, errorKind: s.errorCategory ?? "AGENT_FAILED" };
    return { success: true, content: s.reply ?? "", conversationId: s.conversationId, toolCalls: s.toolCalls };
  }
  /**
   * Who a `bank.*`, `payments.*` or bank route call acts as, from the run's identity, as the platform's connector
   * rule sees it: a signed-in person (the default owner too), an app's visitor (an app user or an anonymous visitor,
   * through the fixture's `app`, else the project's only app), or a system run with neither.
   */
  bankCaller(identity) {
    if (identity.kind === "SYSTEM") return { person: null, app: null };
    if (identity.kind === "ANONYMOUS" || identity.isAppUser) {
      const named = this.bank.appName();
      const app = named !== void 0 ? this.apps.find((a) => String(a.logicalId) === named || String(a.name ?? "") === named) : this.apps.length === 1 ? this.apps[0] : void 0;
      const names = [app ? String(app.logicalId) : named, app?.name !== void 0 ? String(app.name) : void 0].filter((n) => !!n);
      return { person: null, app: names.length ? names : null };
    }
    const ids = [identity.id, identity.email].filter((x) => !!x);
    return { person: { ids, teams: identity.teams }, app: null };
  }
  /** The `autessa.autessadb.*` paths for an app. */
  /** A call the app makes that a dev seed can answer with a stub. */
  httpSdk(path, body, as) {
    return this.sdk({ tool: { logicalId: "app" }, identity: this.identityOf(as) }, path, body);
  }
  httpTable(path, body, as) {
    const ref = /^\{\{\s*ref:(.+?)\s*\}\}$/.exec(String(body?.tableId ?? ""));
    const req = ref ? { ...body, tableId: ref[1] } : body;
    const frame = { tool: { logicalId: "app" }, identity: this.identityOf(as) };
    return this.sdkTable(frame, path, req);
  }
};
function triggerMatches(condition, event, row, before) {
  const wanted = String(condition?.event ?? "ANY").toUpperCase();
  if (wanted !== "ANY" && wanted !== event) return false;
  for (const f of condition?.columnFilters ?? []) {
    const v = row[f.columnName];
    const want = cellValue(f.compareValue);
    const op = String(f.operator);
    const ok = op === "EQUALS" ? String(v) === String(want) : op === "NOT_EQUALS" ? String(v) !== String(want) : op === "NULL" ? v === null || v === void 0 : op === "NOT_NULL" ? v !== null && v !== void 0 : op === "CHANGED" ? before !== null && JSON.stringify(before[f.columnName]) !== JSON.stringify(v) : true;
    if (!ok) return false;
  }
  return true;
}
function contains(text, needle) {
  return String(text).toLowerCase().includes(String(needle).toLowerCase());
}
function stubMatches(kind, when, r) {
  if (when === void 0 || when === null) return true;
  switch (kind) {
    case "llm":
      return (when.userContains === void 0 || contains(r.user, when.userContains)) && (when.systemContains === void 0 || contains(r.system, when.systemContains));
    case "agent":
      return (when.agent === void 0 || when.agent === r.agent) && (when.messageContains === void 0 || contains(r.message, when.messageContains)) && (when.turn === void 0 || Number(when.turn) === Number(r.turn ?? 1));
    case "http":
      return (when.method === void 0 || String(when.method).toUpperCase() === r.method) && (when.url === void 0 || urlMatches(String(when.url), r.url));
    case "sms":
    case "email":
      return when.to === void 0 || when.to === r.to;
    case "tool":
      return when.tool === void 0 || when.tool === r.tool;
    default:
      return when.path === void 0 || when.path === r.path;
  }
}
function parseDuration(text) {
  const m = /^\s*(\d+(?:\.\d+)?)\s*(ms|s|m|h|d)\s*$/.exec(text);
  if (!m) throw new Error(`Not a duration: "${text}". Use 500ms, 30s, 5m, 2h or 3d.`);
  return Number(m[1]) * { ms: 1, s: 1e3, m: 6e4, h: 36e5, d: 864e5 }[m[2]];
}

// src/harness/core/http.ts
init_cjs_shims();
var TABLE_ROUTES = {
  query: "query",
  "get-data": "getData",
  "get-single-row": "getSingleRow",
  insert: "insert",
  update: "update",
  "delete-row": "deleteRow"
};
var devConversations = 0;
function handleHttp(backend, dev2, method, path, bodyText) {
  const body = bodyText ? safeJson(bodyText) : {};
  const actor = dev2.actors.find((a) => a.id === dev2.actorId) ?? dev2.actors[0];
  const as = actor ? actor.as : null;
  if (path === "/__autessa/state") {
    return { status: 200, body: { actor: actor?.id ?? null, actors: dev2.actors.map((a) => ({ id: a.id, label: a.label, group: a.group ?? "" })) } };
  }
  if (path === "/__autessa/actor" && method === "POST") {
    if (!dev2.actors.some((a) => a.id === body.id)) return { status: 400, body: { errors: [`No actor ${String(body.id)}.`] } };
    dev2.actorId = String(body.id);
    return { status: 200, body: { actor: dev2.actorId } };
  }
  if (path === "/__autessa/reset" && method === "POST") {
    dev2.reset();
    return { status: 200, body: { ok: true } };
  }
  if (path === "/__autessa/calls") return { status: 200, body: { calls: backend.calls() } };
  if (path === "/clients/tool/execute" && method === "POST") {
    return { status: 200, body: backend.httpTool(String(body.toolId), body.variables ?? {}, as) };
  }
  const table = /^\/clients\/autessadb\/([a-z-]+)$/.exec(path);
  if (table && method === "POST" && TABLE_ROUTES[table[1]]) {
    const r = backend.httpTable(`autessadb.query.${TABLE_ROUTES[table[1]]}`, body, as);
    if (r.ok) return { status: 200, body: r.data };
    return { status: r.status ?? 400, body: { errors: r.errors } };
  }
  const agent = /^\/clients\/agents\/([a-z-]+)$/.exec(path);
  if (agent?.[1] === "execute-create" && method === "POST") return { status: 200, body: { conversationId: backend.input.models === "autessa" ? `local-conversation-${++devConversations}` : "local-conversation" } };
  if (agent && method === "POST") {
    const text = String(body.message ?? body.text ?? body.input?.[0]?.content ?? "");
    const conversationId = typeof body.conversationId === "string" && body.conversationId !== "local-conversation" ? body.conversationId : void 0;
    const r = backend.agentReply(String(body.agentId ?? ""), text, conversationId);
    return r.success ? { status: 200, body: { text: r.content, content: r.content, conversationId: r.conversationId, output: [{ outputType: "TEXT", content: r.content }] } } : { status: 400, body: { errors: [r.error] } };
  }
  if (path === "/public/custom-apps-v2/credential" || path === "/public/custom-apps-v2/session/validate") {
    return { status: 200, body: { jwt: "local-dev", expiresAt: new Date(backend.now() + 36e5).toISOString(), valid: true } };
  }
  if (path.startsWith("/autessa_poweruser/") && method === "POST") {
    const r = backend.httpSdk(`poweruser.${path.slice("/autessa_poweruser/".length).split("/").join(".")}`, body, as);
    return r.ok ? { status: 200, body: r.data ?? {} } : { status: r.status ?? 400, body: r.body ?? { errors: r.errors } };
  }
  if (path.startsWith("/clients/") || path.startsWith("/public/custom-apps-v2/")) {
    return { status: 501, body: { errors: [`${path} isn't available in autessa-cdk dev.`] } };
  }
  return null;
}
function safeJson(text) {
  try {
    return JSON.parse(text);
  } catch {
    return {};
  }
}
var DEV_BAR = `<script>(function () {
  var realFetch = window.fetch.bind(window);
  // Calls an app builds against the real API come here instead.
  window.fetch = function (input, init) {
    var url = typeof input === 'string' ? input : input && input.url;
    if (typeof url === 'string') {
      var m = /^https:\\/\\/api[.a-z0-9-]*\\.autessa\\.com(\\/.*)$/.exec(url);
      if (m) input = typeof input === 'string' ? m[1] : new Request(m[1], input);
    }
    return realFetch(input, init);
  };
  // The bar lives in a shadow root, so the app's own CSS (select, label, button rules) can't restyle it.
  var BAR_CSS = [
    ':host{all:initial}',
    '.bar{position:fixed;z-index:2147483647;display:flex;gap:8px;align-items:center;padding:6px 10px 6px 4px;',
    'background:#111827;color:#f9fafb;font:13px/1.4 system-ui,-apple-system,"Segoe UI",sans-serif;border-radius:8px;',
    'box-shadow:0 4px 16px rgba(0,0,0,.3);user-select:none}',
    '.grip{all:unset;cursor:grab;color:#9ca3af;padding:4px 6px;border-radius:4px;font-size:14px;line-height:1;letter-spacing:-2px}',
    '.grip:hover,.grip:focus-visible{color:#f9fafb;background:#374151}',
    '.grip:focus-visible{outline:2px solid #a5b4fc;outline-offset:1px}',
    '.dragging .grip{cursor:grabbing}',
    'label{display:flex;align-items:center;gap:6px;color:#f9fafb;margin:0;font:inherit}',
    'select,button{font:inherit;color:#111827;background:#fff;border:1px solid #d1d5db;border-radius:6px;padding:3px 6px;margin:0}',
    'select{max-width:240px}',
    'option,optgroup{color:#111827;background:#fff}',
    'button{cursor:pointer}',
    'select:focus-visible,button:focus-visible{outline:2px solid #a5b4fc;outline-offset:1px}'
  ].join('');
  var POS_KEY = 'autessa-dev-bar-position';
  function savedPosition() {
    try { var p = JSON.parse(localStorage.getItem(POS_KEY) || 'null'); return p && typeof p.x === 'number' && typeof p.y === 'number' ? p : null; } catch (e) { return null; }
  }
  function savePosition(p) {
    try { if (p) localStorage.setItem(POS_KEY, JSON.stringify(p)); else localStorage.removeItem(POS_KEY); } catch (e) { /* storage off: position just isn't kept */ }
  }
  function start() {
    realFetch('/__autessa/state').then(function (r) { return r.json(); }).then(function (s) {
      var host = document.createElement('div');
      host.id = 'autessa-dev-bar';
      var root = host.attachShadow ? host.attachShadow({ mode: 'open' }) : host;
      var style = document.createElement('style');
      style.textContent = BAR_CSS;
      root.appendChild(style);
      var bar = document.createElement('div');
      bar.className = 'bar';
      bar.setAttribute('role', 'region');
      bar.setAttribute('aria-label', 'Local preview controls');
      var grip = document.createElement('button');
      grip.type = 'button';
      grip.className = 'grip';
      grip.textContent = '\u2807\u2807';
      grip.title = 'Drag to move. Arrow keys move it too. Double-click to put it back in the corner.';
      grip.setAttribute('aria-label', 'Move the preview bar');
      bar.appendChild(grip);
      // Where the bar sits: the bottom-right corner, or wherever it was last dragged (kept inside the window).
      function place(p) {
        if (!p) { bar.style.left = ''; bar.style.top = ''; bar.style.right = '12px'; bar.style.bottom = '12px'; return; }
        var w = bar.offsetWidth || 300, h = bar.offsetHeight || 40;
        var x = Math.max(4, Math.min(p.x, window.innerWidth - w - 4));
        var y = Math.max(4, Math.min(p.y, window.innerHeight - h - 4));
        bar.style.right = ''; bar.style.bottom = ''; bar.style.left = x + 'px'; bar.style.top = y + 'px';
        return { x: x, y: y };
      }
      function current() { var r = bar.getBoundingClientRect(); return { x: r.left, y: r.top }; }
      grip.addEventListener('pointerdown', function (e) {
        if (e.button !== 0) return;
        e.preventDefault();
        var start = current(), ox = e.clientX, oy = e.clientY;
        bar.classList.add('dragging');
        grip.setPointerCapture(e.pointerId);
        function move(ev) { place({ x: start.x + ev.clientX - ox, y: start.y + ev.clientY - oy }); }
        function up() {
          bar.classList.remove('dragging');
          grip.removeEventListener('pointermove', move);
          grip.removeEventListener('pointerup', up);
          grip.removeEventListener('pointercancel', up);
          savePosition(current());
        }
        grip.addEventListener('pointermove', move);
        grip.addEventListener('pointerup', up);
        grip.addEventListener('pointercancel', up);
      });
      grip.addEventListener('keydown', function (e) {
        var step = e.shiftKey ? 40 : 10, d = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[e.key];
        if (!d) return;
        e.preventDefault();
        var p = current();
        savePosition(place({ x: p.x + d[0], y: p.y + d[1] }));
      });
      grip.addEventListener('dblclick', function () { savePosition(null); place(null); });
      window.addEventListener('resize', function () { var p = savedPosition(); if (p) place(p); });
      var label = document.createElement('label');
      label.textContent = 'Local preview, signed in as';
      var select = document.createElement('select');
      var groups = {};
      s.actors.forEach(function (a) {
        var parent = select;
        if (a.group) {
          parent = groups[a.group];
          if (!parent) { parent = document.createElement('optgroup'); parent.label = a.group; select.appendChild(parent); groups[a.group] = parent; }
        }
        var o = document.createElement('option');
        o.value = a.id; o.textContent = a.label; o.selected = a.id === s.actor;
        parent.appendChild(o);
      });
      select.onchange = function () {
        realFetch('/__autessa/actor', { method: 'POST', body: JSON.stringify({ id: select.value }) }).then(function () { location.href = '/'; });
      };
      label.appendChild(select);
      var reset = document.createElement('button');
      reset.type = 'button';
      reset.textContent = 'Reset data';
      reset.onclick = function () { realFetch('/__autessa/reset', { method: 'POST' }).then(function () { location.reload(); }); };
      bar.appendChild(label);
      bar.appendChild(reset);
      root.appendChild(bar);
      document.body.appendChild(host);
      place(savedPosition());
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();</script>`;
function withDevBar(html) {
  const at = html.search(/<head[^>]*>/i);
  if (at < 0) return DEV_BAR + html;
  const end = html.indexOf(">", at) + 1;
  return html.slice(0, end) + DEV_BAR + html.slice(end);
}
var DEV_LIBRARY_MARKER = ".autessa-dev";
var DEV_AUTH = `
export function _postToVerifiedParent(_message: unknown): boolean {
  return false;
}
export function _verifiedParentOrigin(): string | null {
  return null;
}
const credential = async (): Promise<TemporaryCredential> => ({ jwt: 'local-dev', expiresAt: new Date(Date.now() + 3600000).toISOString() } as TemporaryCredential);
export const AuthService = {
  waitForInit: async (): Promise<void> => undefined,
  isReady: (): boolean => true,
  getTemporaryCredential: (_options?: { forceRefresh?: boolean }) => credential(),
  getPoweruserCredential: (_options?: { forceRefresh?: boolean }) => credential(),
  clearCache: (): void => undefined,
  getAppUserInfo: (): AppUserInfo | null => null,
  waitForAppUserInfo: async (): Promise<AppUserInfo | null> => null,
  canSignOut: (): boolean => false,
  signOut: async (): Promise<boolean> => false,
  deleteAccount: async (): Promise<boolean> => false,
};
`;
function devLibrary(kit) {
  const out = {};
  for (const [path, text] of Object.entries(kit)) out[path] = text.split("{{AUTESSA_BASE_URL}}").join("");
  const types = (kit["services/auth.ts"] ?? "").match(/^export interface \w+ \{[\s\S]*?^\}$/gm) ?? [];
  out["services/auth.ts"] = `// Written by autessa-cdk dev for local builds. The platform writes the real file when it publishes.

${types.join("\n\n")}
${DEV_AUTH}`;
  return out;
}

// src/harness/core/cases.ts
init_cjs_shims();
var FILE_KEYS = ["name", "clock", "as", "seed", "bank", "stubs", "models", "cases"];
var CASE_KEYS = ["name", "clock", "seed", "bank", "stubs", "models", "run", "as", "inputs", "advance", "expect", "steps", "skip"];
var STEP_KEYS = ["run", "inputs", "as", "advance", "clock", "seed", "expect"];
var EXPECT_KEYS = ["ok", "response", "responseText", "error", "rows", "calls", "changes", "logs"];
var STUB_KINDS = { llm: "llm", agents: "agent", http: "http", sms: "sms", email: "email", tools: "tool", sdk: "sdk", helpers: "helper" };
function unknownKeys2(o, allowed, where) {
  for (const k of Object.keys(o ?? {})) {
    if (!allowed.includes(k)) throw new Error(`${where}: unknown key "${k}". Expected one of: ${allowed.join(", ")}.`);
  }
}
function mismatch(expected, actual, path) {
  if (expected && typeof expected === "object" && !Array.isArray(expected)) {
    if ("$any" in expected) return actual === void 0 ? `${path}: expected a value` : null;
    if ("$absent" in expected) return actual === void 0 || actual === null ? null : `${path}: expected nothing, got ${JSON.stringify(actual)}`;
    if ("$contains" in expected) return String(actual).includes(String(expected.$contains)) ? null : `${path}: expected text containing ${JSON.stringify(expected.$contains)}, got ${JSON.stringify(actual)}`;
    if ("$matches" in expected) return new RegExp(String(expected.$matches)).test(String(actual)) ? null : `${path}: expected a match for /${expected.$matches}/, got ${JSON.stringify(actual)}`;
    if ("$gte" in expected) return Number(actual) >= Number(expected.$gte) ? null : `${path}: expected at least ${expected.$gte}, got ${JSON.stringify(actual)}`;
    if ("$lte" in expected) return Number(actual) <= Number(expected.$lte) ? null : `${path}: expected at most ${expected.$lte}, got ${JSON.stringify(actual)}`;
    if (actual === null || typeof actual !== "object") return `${path}: expected an object, got ${JSON.stringify(actual)}`;
    for (const k of Object.keys(expected)) {
      const m = mismatch(expected[k], actual[k], `${path}.${k}`);
      if (m) return m;
    }
    return null;
  }
  if (Array.isArray(expected)) {
    if (!Array.isArray(actual)) return `${path}: expected a list, got ${JSON.stringify(actual)}`;
    if (actual.length !== expected.length) return `${path}: expected ${expected.length} items, got ${actual.length}`;
    for (let i = 0; i < expected.length; i++) {
      const m = mismatch(expected[i], actual[i], `${path}[${i}]`);
      if (m) return m;
    }
    return null;
  }
  return expected === actual || expected === null && actual === void 0 ? null : `${path}: expected ${JSON.stringify(expected)}, got ${JSON.stringify(actual)}`;
}
function checkList(list, spec, where, out) {
  if (Array.isArray(spec)) spec = { equals: spec };
  if (typeof spec === "number") spec = { count: spec };
  unknownKeys2(spec, ["count", "contains", "none", "equals", "where"], where);
  const rows = spec.where ? list.filter((r) => mismatch(spec.where, r, "") === null) : list;
  if (spec.count !== void 0 && rows.length !== spec.count) out.push(`${where}: expected ${spec.count}, got ${rows.length}`);
  for (const want of spec.contains ?? []) {
    if (!rows.some((r) => mismatch(want, r, "") === null)) out.push(`${where}: nothing matches ${JSON.stringify(want)}. Got ${JSON.stringify(rows).slice(0, 400)}`);
  }
  for (const not of spec.none ?? []) {
    if (rows.some((r) => mismatch(not, r, "") === null)) out.push(`${where}: expected nothing matching ${JSON.stringify(not)}`);
  }
  if (spec.equals) {
    const m = mismatch(spec.equals, rows, where);
    if (m) out.push(m);
  }
}
function checkExpect(b, r, e, out) {
  e = e ?? {};
  unknownKeys2(e, EXPECT_KEYS, "expect");
  const wantOk = e.ok ?? e.error === void 0;
  if (r.ok !== wantOk) out.push(wantOk ? `the tool failed: ${r.error}` : "expected the tool to fail, but it succeeded");
  if (e.error !== void 0) {
    const spec = typeof e.error === "string" ? { contains: e.error } : e.error;
    if (spec.category !== void 0 && spec.category !== r.errorCategory) out.push(`error category: expected ${spec.category}, got ${r.errorCategory}`);
    if (spec.contains !== void 0 && !String(r.error ?? "").includes(String(spec.contains))) out.push(`error: expected text containing ${JSON.stringify(spec.contains)}, got ${JSON.stringify(r.error)}`);
  }
  if (e.responseText !== void 0) {
    const m = mismatch(e.responseText, r.response, "responseText");
    if (m) out.push(m);
  }
  if (e.response !== void 0) {
    const m = mismatch(e.response, r.json === null ? r.response : r.json, "response");
    if (m) out.push(m);
  }
  for (const t of Object.keys(e.rows ?? {})) checkList(b.rows(t), e.rows[t], `rows.${t}`, out);
  for (const k of Object.keys(e.calls ?? {})) checkList(r.calls.filter((c) => c.kind === k), e.calls[k], `calls.${k}`, out);
  for (const t of Object.keys(e.changes ?? {})) {
    const want = e.changes[t];
    unknownKeys2(want, ["inserted", "updated", "deleted"], `changes.${t}`);
    const got = r.changes[t] ?? { inserted: [], updated: [], deleted: [] };
    for (const k of ["inserted", "updated", "deleted"]) {
      if (want[k] !== void 0) checkList(got[k], want[k], `changes.${t}.${k}`, out);
    }
  }
  if (e.logs !== void 0) {
    const needles = Array.isArray(e.logs) ? e.logs : [e.logs];
    for (const n of needles) if (!r.logs.some((l) => l.includes(String(n)))) out.push(`logs: nothing contains ${JSON.stringify(n)}`);
  }
}
function applyStubs(b, stubs, where) {
  unknownKeys2(stubs, Object.keys(STUB_KINDS), where);
  const add = (s) => {
    try {
      b.stub(s);
    } catch (e) {
      throw new Error(`${where}: ${e.message}`);
    }
  };
  for (const key of Object.keys(stubs ?? {})) {
    const kind = STUB_KINDS[key];
    const v = stubs[key];
    if (Array.isArray(v)) {
      for (const s of [...v].reverse()) add({ kind, ...s.when !== void 0 ? { when: s.when } : {}, ...s.times !== void 0 ? { times: s.times } : {}, reply: s.reply ?? s });
    } else if (key === "tools" || key === "agents" || key === "sdk" || key === "helpers") {
      const field = key === "tools" ? "tool" : key === "agents" ? "agent" : "path";
      for (const name of Object.keys(v)) add({ kind, when: { [field]: name }, reply: v[name] });
    } else {
      add({ kind, reply: v });
    }
  }
}
function seedAll(b, seed) {
  for (const t of Object.keys(seed ?? {})) b.seed(t, seed[t]);
}
function modelsOf(v, where) {
  if (v === void 0 || v === null) return void 0;
  if (v !== "stub" && v !== "autessa") throw new Error(`${where}: models must be "stub" or "autessa", not ${JSON.stringify(v)}.`);
  return v;
}
function runOne(b, s, as, models) {
  const name = String(s.run);
  const isTool = b.toolsByLogicalId.has(name) || [...b.toolsByLogicalId.values()].some((t) => t.name === name);
  if (isTool || !b.agents.has(name)) return b.run(name, s.inputs ?? {}, as === void 0 ? {} : { as });
  const message = typeof s.inputs === "string" ? s.inputs : s.inputs?.message;
  if (typeof message !== "string") throw new Error(`Running agent ${name} needs inputs.message: what the user says.`);
  return b.runAgent(name, message, { models: models ?? "stub", ...as === void 0 ? {} : { as } });
}
function step(b, s, fallbackAs, out, models) {
  if (s.clock !== void 0) b.setClock(s.clock);
  if (s.advance !== void 0) b.advance(s.advance);
  if (s.seed) seedAll(b, s.seed);
  if (s.run === void 0) throw new Error('A case or step needs "run": the tool or agent to run.');
  const as = s.as !== void 0 ? s.as : fallbackAs;
  const r = runOne(b, s, as, models);
  checkExpect(b, r, s.expect, out);
  if (out.length && r.unstubbed.length) out.push(`no stub answered: ${r.unstubbed.join("; ")}`);
  if (out.length) {
    const tail = r.logs.slice(-3);
    if (tail.length) out.push(`last logs:
      ${tail.join("\n      ")}`);
  }
}
function runCaseFile(b, doc, file, only) {
  const result = { file, name: String(doc?.name ?? file), cases: [] };
  try {
    unknownKeys2(doc, FILE_KEYS, file);
    if (!Array.isArray(doc.cases)) throw new Error(`${file}: needs a "cases" list.`);
  } catch (e) {
    result.cases.push({ name: "(file)", ok: false, failures: [e.message] });
    return result;
  }
  for (const c of doc.cases) {
    const name = String(c.name ?? `case ${result.cases.length + 1}`);
    if (c.skip || only && !name.includes(only)) continue;
    const failures = [];
    try {
      unknownKeys2(c, CASE_KEYS, `case "${name}"`);
      b.reset();
      if (doc.clock !== void 0) b.setClock(doc.clock);
      if (c.clock !== void 0) b.setClock(c.clock);
      seedAll(b, doc.seed);
      seedAll(b, c.seed);
      if (c.bank !== void 0) b.setBank(c.bank);
      else if (doc.bank !== void 0) b.setBank(doc.bank);
      applyStubs(b, doc.stubs, `${file} stubs`);
      applyStubs(b, c.stubs, `case "${name}" stubs`);
      b.snapshot();
      const as = c.as !== void 0 ? c.as : doc.as;
      const models = modelsOf(c.models, `case "${name}"`) ?? modelsOf(doc.models, file);
      if (c.steps) {
        for (const s of c.steps) {
          unknownKeys2(s, STEP_KEYS, `case "${name}" step`);
          step(b, s, as, failures, models);
          if (failures.length) break;
        }
      } else {
        step(b, { run: c.run, inputs: c.inputs, advance: c.advance, expect: c.expect }, as, failures, models);
      }
    } catch (e) {
      failures.push(e.message);
    }
    result.cases.push({ name, ok: failures.length === 0, failures });
  }
  return result;
}
function formatReport(results) {
  const lines = [];
  let passed = 0;
  let failed = 0;
  for (const f of results) {
    lines.push(f.name);
    for (const c of f.cases) {
      if (c.ok) passed++;
      else failed++;
      lines.push(`  ${c.ok ? "ok  " : "FAIL"} ${c.name}`);
      for (const m of c.failures) lines.push(`       ${m}`);
    }
  }
  lines.push("", `${passed} passed, ${failed} failed`);
  return lines.join("\n");
}
function allPassed(results) {
  return results.every((f) => f.cases.every((c) => c.ok));
}

// src/harness/core/checks.ts
init_cjs_shims();
var MAX_RESOURCES = 1500;
var DEFAULT_MAX_TOOLS = 200;
var LOGICAL_ID = /^[A-Za-z][A-Za-z0-9_.-]{0,99}$/;
var TABLE_NAME = /^[A-Za-z][A-Za-z0-9_]*$/;
var REF = /\{\{\s*ref:([A-Za-z][A-Za-z0-9_.-]*)\s*\}\}/g;
var SECRET = /\{\{\s*secret:([A-Za-z][A-Za-z0-9_.-]{0,99})\s*\}\}/g;
var VARIABLE = /\{\{\s*([A-Za-z_][A-Za-z0-9_.-]*)\s*\}\}/g;
var SECRET_CALL = /\bsecrets\.(?:ref|verifyHmacSha256|verifyHmac|hmac|signJwtHs256)\(\s*(['"])([^'"]+)\1/g;
var LITERAL_TOOL = /\btools\.invokeById\(\s*(['"])(?!\{\{)([^'"]+)\1/g;
var METRIC_CALL = /\bmetrics\.(?:count|gauge)\(\s*(['"])([A-Za-z][A-Za-z0-9_]*)\1/g;
var BUILT_IN_COLUMNS = ["id", "created_at", "updated_at"];
var LEVELS = ["VIEW", "READ", "USE", "WRITE", "EDIT", "PUBLISH", "ADMIN", "REVEAL"];
var TEXT_TYPES = ["SHORT_TEXT", "LONG_TEXT", "ULTRA_LONG_TEXT"];
var REFERENCE_FIELDS = {
  tableId: ["tables"],
  toolId: ["tools"],
  agentId: ["agents"],
  managerId: ["managers"],
  agentRef: ["agents"],
  verifierToolId: ["tools"],
  targetRef: ["tools", "agents", "managers"],
  autessaDbTableRef: ["tables"],
  mcpServerRef: ["mcpServers"]
};
function globalCall(name) {
  return new RegExp(`(?<![\\w$.])${name}\\s*\\(|\\bglobalThis\\s*(?:\\?\\.|\\.)\\s*${name}\\s*\\(|\\bglobalThis\\s*\\[\\s*(['"\`])${name}\\1\\s*\\]\\s*\\(`);
}
var BROWSER_APIS = [
  [globalCall("fetch"), "fetch"],
  [globalCall("setTimeout"), "setTimeout"],
  [globalCall("setInterval"), "setInterval"],
  [globalCall("require"), "require"],
  [/(?<![\w$.])process\.env\b/, "process"]
];
function stripComments(text) {
  return text.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:'"])\/\/.*$/gm, "$1");
}
function matchAll(re, text) {
  const out = [];
  const r = new RegExp(re.source, re.flags);
  for (let m = r.exec(text); m; m = r.exec(text)) out.push(m);
  return out;
}
function checkManifest(input) {
  const errors = [];
  const warnings = [];
  const error = (code, message) => void errors.push({ code, message });
  const warn = (code, message) => void warnings.push({ code, message });
  const m = input.manifest;
  const res = m.resources ?? {};
  const kindOf = /* @__PURE__ */ new Map();
  const counts = {};
  if (m.schemaVersion !== 2) error("SCHEMA_VERSION", `The manifest is schemaVersion ${String(m.schemaVersion)}; the deploy API needs 2.`);
  let total = 0;
  const register = (id, kind) => {
    if (typeof id !== "string" || !LOGICAL_ID.test(id)) {
      error("BAD_LOGICAL_ID", `${kind}: "${String(id)}" isn't a valid logicalId. Start with a letter; use letters, numbers, ".", "_" and "-".`);
      return;
    }
    if (kindOf.has(id)) error("DUPLICATE_LOGICAL_ID", `logicalId "${id}" is used more than once.`);
    kindOf.set(id, kind);
  };
  for (const kind of Object.keys(res)) {
    for (const r of res[kind] ?? []) {
      register(r.logicalId, kind);
      total++;
    }
    counts[kind] = (res[kind] ?? []).length;
  }
  for (const a of m.apps ?? []) register(a.logicalId, "apps");
  if ((m.apps ?? []).length) counts["apps"] = m.apps.length;
  for (const r of m.permissions?.roles ?? []) register(r.logicalId, "roles");
  for (const t of m.permissions?.teams ?? []) register(t.logicalId, "teams");
  if (total > MAX_RESOURCES) error("TOO_MANY_RESOURCES", `A project can have at most ${MAX_RESOURCES} resources; this one has ${total}. Combine some, or split the project into two.`);
  const maxTools = input.maxTools ?? DEFAULT_MAX_TOOLS;
  const toolCount = (res.tools ?? []).length;
  if (toolCount > maxTools) error("TOOL_LIMIT", `This project has ${toolCount} tools, and the limit is ${maxTools}. Use fewer tools, or ask Autessa to raise your company's limit. If it is already higher, set limits.maxTools on the stage.`);
  else if (toolCount >= maxTools * 0.9) warn("TOOL_LIMIT", `This project has ${toolCount} tools, close to the limit of ${maxTools}. Tools already in the tenant count too.`);
  const columnsOf = /* @__PURE__ */ new Map();
  for (const t of res.tables ?? []) {
    const id = String(t.logicalId);
    const schema = t.schema ?? {};
    const columns = schema.columnDefinitions ?? t.columns ?? [];
    columnsOf.set(id, columns);
    const nameOf = (c) => String(c.columnName ?? c.name);
    if (schema.tableName && !TABLE_NAME.test(String(schema.tableName))) error("BAD_TABLE_NAME", `Table "${id}": the name "${schema.tableName}" must start with a letter and use only letters, numbers and underscores.`);
    if (Array.isArray(t.seedData) && t.seedData.length) error("SEED_DATA", `Table "${id}": seedData isn't loaded by a deploy, so these rows would never appear. Remove it, and load the rows with a tool.`);
    for (const index of schema.indexes ?? []) {
      const list = index.columns ?? [];
      const missing = list.find((name) => !BUILT_IN_COLUMNS.includes(name) && !columns.some((c) => nameOf(c) === name));
      if (!list.length) error("BAD_INDEX", `Table "${id}": an index must name at least one column.`);
      else if (new Set(list).size !== list.length) error("BAD_INDEX", `Table "${id}": the index on "${list.join(", ")}" names a column twice.`);
      else if (missing !== void 0) error("BAD_INDEX", `Table "${id}": the index names "${missing}", which is not one of its columns.`);
    }
    for (const trigger of schema.dbTriggers ?? []) {
      const toolId = trigger.invokeToolActionConfig?.toolExecutionRequest?.toolId;
      if (toolId !== void 0 && kindOf.get(String(toolId)) !== "tools") error("BAD_REFERENCE", `Table "${id}": trigger "${String(trigger.triggerName)}" runs "${String(toolId)}", which is not a project tool.`);
    }
  }
  const secretNames = new Set((res.secretRefs ?? []).map((s) => String(s.name)));
  const sealedByDeploy = new Set((res.appKeys ?? []).map((k) => String(k.secretName)));
  const secretIds = new Set([...res.secretRefs ?? [], ...res.appKeys ?? []].map((s) => String(s.logicalId)));
  const checkRefs = (where, text2) => {
    for (const r of matchAll(REF, text2)) {
      if (!kindOf.has(r[1])) error("BAD_REFERENCE", `${where} names {{ref:${r[1]}}}, which is not in the project.`);
    }
    for (const s of matchAll(SECRET, text2)) {
      if (!secretIds.has(s[1])) error("MISSING_SECRET", `${where} names {{secret:${s[1]}}}, which is not a SecretRef in the project.`);
    }
  };
  const walkRefs = (where, v) => {
    if (Array.isArray(v)) v.forEach((x) => walkRefs(where, x));
    else if (v && typeof v === "object") {
      for (const k of Object.keys(v)) {
        const kinds = REFERENCE_FIELDS[k];
        const x = v[k];
        if (kinds && typeof x === "string" && x !== "" && !x.includes("{{") && !x.includes("@@{") && !kinds.includes(kindOf.get(x) ?? "")) {
          error(k.startsWith("table") || k.endsWith("TableRef") ? "UNDECLARED_TABLE" : "BAD_REFERENCE", `${where}: ${k} "${x}" is not a ${kinds.join(" or ").replace(/s\b/g, "")} in the project.`);
        }
        walkRefs(where, x);
      }
    }
  };
  const usedSecrets = /* @__PURE__ */ new Set();
  const metricNames = new Set((res.metrics ?? []).map((x) => String(x.name ?? x.logicalId)));
  for (const t of res.tools ?? []) {
    const id = String(t.logicalId);
    const where = `Tool "${id}"`;
    const config = t.tool?.toolConfig;
    checkRefs(where, JSON.stringify(t));
    walkRefs(where, config?.config ?? {});
    const gate = t.tool?.authGate;
    if (gate) {
      walkRefs(where, gate);
      if (gate.enabled !== false && (gate.methods ?? []).includes("APP_RECORD") && (!gate.verifierToolId || !(gate.verifyFields ?? []).length)) {
        error("BAD_GATE", `${where}: an APP_RECORD gate needs verifierToolId and verifyFields.`);
      }
    }
    const hash = t.source?.hash;
    const inline = typeof config?.config?.script === "string" ? config.config.script : void 0;
    if (hash === void 0 && inline === void 0 && !config?.toolType) {
      error("EMPTY_TOOL", `${where} has no source and no tool type, so there is nothing to run.`);
      continue;
    }
    const source = hash !== void 0 ? input.sources[hash] : inline;
    if (hash !== void 0 && source === void 0) {
      error("MISSING_SOURCE", `${where}: its source file ${String(t.source?.path)} is missing.`);
      continue;
    }
    if (source === void 0) continue;
    checkRefs(where, source);
    const parsed = input.parse(wrapScript(source.replace(REF, "ref").replace(SECRET, "secret")));
    if (parsed) error("SCRIPT_SYNTAX", `${where}: ${parsed}`);
    const code = stripComments(source);
    if (/\btools\.invoke\s*\(/.test(code)) error("UNKNOWN_HELPER", `${where} calls tools.invoke, which AutessaScript doesn't have. Use tools.invokeById("{{ref:<tool>}}", ...).`);
    for (const [re, name] of BROWSER_APIS) if (re.test(code)) error("SANDBOX", `${where} uses ${name}, which doesn't exist in AutessaScript, so it fails with a ReferenceError. HTTP goes through api.*.`);
    if (/^\s*await\s/m.test(code)) error("SANDBOX", `${where} uses top-level await. Scripts are synchronous.`);
    const seen = /* @__PURE__ */ new Set();
    for (const u of findUnknownSdkUses(source)) {
      if (seen.has(u.path)) continue;
      seen.add(u.path);
      error("UNKNOWN_SDK_METHOD", `${where} (${hash !== void 0 && t.source?.path ? `${String(t.source.path)}, ` : ""}line ${u.line}): ${u.message}`);
    }
    for (const s of matchAll(SECRET_CALL, code)) {
      usedSecrets.add(s[2]);
      if (!s[2].includes("{{") && !secretNames.has(s[2]) && !sealedByDeploy.has(s[2])) error("MISSING_SECRET", `${where} uses secret "${s[2]}", which no SecretRef in the project names.`);
    }
    for (const name of new Set(matchAll(METRIC_CALL, code).map((x) => x[2]))) {
      if (!metricNames.has(name)) warn("UNDECLARED_METRIC", `${where} sends metric "${name}", which the project doesn't declare, so it isn't kept. Add a Metric named "${name}".`);
    }
    for (const l of matchAll(LITERAL_TOOL, code)) warn("HARD_CODED_ID", `${where} hard-codes tool id "${l[2]}". Ids differ per tenant; use {{ref:<tool>}}.`);
    if (!/\bresponse\.setResponse\s*\(/.test(source) && !/\bmain\s*\(/.test(code.replace(/function\s+main\s*\(/g, ""))) warn("NO_RESPONSE", `${where} never calls response.setResponse, so it returns nothing.`);
  }
  for (const kind of ["agents", "managers", "scheduledEvents", "webhooks"]) {
    for (const r of res[kind] ?? []) {
      const where = `${kind} "${String(r.logicalId)}"`;
      checkRefs(where, JSON.stringify(r));
      walkRefs(where, kind === "agents" || kind === "managers" ? { autessaDbTableRef: r.autessaDbTableRef, mcpServerRef: r.mcpServerRef, targetRef: r.targetRef } : { targetRef: r.targetRef });
      for (const list of [r.toolRefs ?? [], r.agentRefs ?? []]) {
        for (const ref of list) if (!kindOf.has(ref)) error("BAD_REFERENCE", `${where} names "${ref}", which is not in the project.`);
      }
    }
  }
  const toolsById = new Map((res.tools ?? []).map((t) => [String(t.logicalId), t]));
  for (const a of res.agents ?? []) {
    const where = `Agent "${String(a.logicalId)}"`;
    const s = a.agent ?? {};
    if (!String(s.agentInstructions ?? s.instructions ?? "").trim()) warn("NO_INSTRUCTIONS", `${where} has no instructions, so it runs without instructions of its own.`);
    if (s.maxIterations !== void 0 && !(Number.isInteger(s.maxIterations) && s.maxIterations > 0)) error("BAD_AGENT", `${where}: maxIterations must be a whole number above 0, not ${JSON.stringify(s.maxIterations)}.`);
    for (const ref of a.toolRefs ?? []) {
      const t = toolsById.get(ref);
      if (t && !String(t.tool?.description ?? "").trim()) warn("TOOL_NO_DESCRIPTION", `Tool "${ref}" has no description, so ${where} can't tell when to use it.`);
    }
    const table = a.autessaDbTableRef;
    const columns = table ? columnsOf.get(table) : void 0;
    if (columns && !columns.some((c) => TEXT_TYPES.includes(String(c.columnType ?? c.type)))) {
      error("NO_SEARCH_COLUMN", `Agent "${String(a.logicalId)}" searches table "${table}", which has no text column to search.`);
    }
  }
  for (const k of res.appKeys ?? []) {
    const where = `App key "${String(k.logicalId)}"`;
    if (Object.keys(k).some((f) => ["value", "key", "secret"].includes(f))) error("BAD_APP_KEY", `${where}: key values never go in the manifest. Deploy makes the key.`);
    if (secretNames.has(String(k.secretName))) error("BAD_APP_KEY", `${where}: the deploy makes the Secret "${String(k.secretName)}", so it can't also be a SecretRef.`);
    for (const tool of k.boundTools ?? []) if (kindOf.get(String(tool)) !== "tools") error("BAD_REFERENCE", `${where}: boundTools names "${String(tool)}", which is not a project tool.`);
    for (const s of k.scopes ?? []) {
      const kind = kindOf.get(String(s.ref));
      if (!["tables", "tools", "agents", "managers"].includes(kind ?? "")) error("BAD_REFERENCE", `${where}: "${String(s.ref)}" is not a project table, tool, agent or manager.`);
      else if (kind === "tables" && !(s.operations ?? []).length) error("BAD_APP_KEY", `${where}: table "${String(s.ref)}" needs its operations, like ["READ"].`);
    }
  }
  for (const u of res.upgradeSteps ?? []) {
    if (kindOf.get(String(u.tool)) !== "tools") error("BAD_REFERENCE", `Upgrade step "${String(u.logicalId)}": "${String(u.tool)}" is not a project tool.`);
  }
  const names = (where, kind, called, ids) => {
    for (const id of ids) if (id !== void 0 && kindOf.get(String(id)) !== kind) error("BAD_REFERENCE", `${where}: "${String(id)}" is not a project ${called}.`);
  };
  const hasColumns = (where, table, used) => {
    const known = new Set((columnsOf.get(table) ?? []).map((c) => String(c.columnName ?? c.name)));
    for (const name of used) if (known.size && !known.has(name)) error("BAD_COLUMN", `${where}: column "${name}" is not on table "${table}".`);
  };
  const onePerTable = (entries, what) => {
    const seen = /* @__PURE__ */ new Set();
    for (const e of entries) {
      if (seen.has(String(e.table))) error("TWICE", `The table "${String(e.table)}" has two ${what}.`);
      seen.add(String(e.table));
    }
  };
  for (const c of res.liveCounts ?? []) {
    const where = `Live count "${String(c.logicalId)}"`;
    names(where, "tables", "table", [c.table]);
    hasColumns(where, String(c.table), (c.columns ?? []).map((x) => String(x.column ?? x)));
  }
  for (const c of res.changeLogs ?? []) {
    const where = `Change log "${String(c.logicalId)}"`;
    names(where, "tables", "table", [c.table]);
    hasColumns(where, String(c.table), c.columns ?? []);
  }
  onePerTable(res.changeLogs ?? [], "change logs");
  for (const b of res.bucketFeeds ?? []) {
    const where = `Bucket feed "${String(b.logicalId)}"`;
    names(where, "workQueues", "work queue", [b.queue]);
    names(where, "tools", "tool", [b.tool, ...b.fileTools ?? [], ...b.connectionTools ?? []]);
  }
  for (const c of res.checks ?? []) {
    const where = `Check "${String(c.logicalId)}"`;
    names(where, "workQueues", "work queue", [c.queue]);
    names(where, "tools", "tool", [c.tool]);
  }
  for (const u of res.uploadTables ?? []) {
    const where = `Upload table "${String(u.logicalId)}"`;
    names(where, "tables", "table", [u.table]);
    names(where, "workQueues", "work queue", [u.queue]);
    names(where, "tools", "tool", [u.tool]);
  }
  onePerTable(res.uploadTables ?? [], "upload tables");
  for (const u of res.uploadTables ?? []) {
    if (!u.uploadKeys) continue;
    const where = `Upload table "${String(u.logicalId)}": uploadKeys`;
    for (const field of ["managedBy", "actsAs"]) {
      if (kindOf.get(String(u.uploadKeys[field])) !== "roles") error("BAD_REFERENCE", `${where} ${field} names "${String(u.uploadKeys[field])}", which isn't a project role.`);
    }
  }
  for (const n of res.notifyTargets ?? []) names(`Notify target "${String(n.logicalId)}"`, "tools", "tool", [...n.senderTools ?? [], ...n.adminTools ?? []]);
  for (const c of res.content ?? []) {
    const where = `Content "${String(c.logicalId)}"`;
    const table = String(c.table);
    if (kindOf.get(table) !== "tables") {
      error("BAD_REFERENCE", `${where}: "${table}" is not a project table.`);
      continue;
    }
    const types = new Map((columnsOf.get(table) ?? []).map((col) => [String(col.columnName ?? col.name), String(col.columnType ?? col.type)]));
    if (types.get(String(c.key)) !== "SHORT_TEXT") error("BAD_CONTENT", `${where}: key "${String(c.key)}" must be a SHORT_TEXT column of "${table}".`);
    const laterOk = c.whenAddedLater === void 0 || c.whenAddedLater !== null && typeof c.whenAddedLater === "object" && !Array.isArray(c.whenAddedLater);
    const laterKeys = laterOk ? Object.keys(c.whenAddedLater ?? {}) : [];
    const shipped = new Set((c.rows ?? []).flatMap((row) => Object.keys(row)));
    const used = /* @__PURE__ */ new Set([...Object.keys(c.columns ?? {}), ...shipped, ...laterKeys]);
    for (const name of used) if (!types.has(name)) error("BAD_COLUMN", `${where}: column "${name}" is not on table "${table}".`);
    const masked = new Set((columnsOf.get(table) ?? []).filter((col) => col.masked === true).map((col) => String(col.columnName ?? col.name)));
    for (const name of [...shipped, ...laterKeys]) {
      if (masked.has(name)) error("BAD_CONTENT", `${where}: "${name}" is masked, and shipped content isn't secret.`);
    }
    if (!laterOk) error("BAD_CONTENT", `${where}: whenAddedLater is an object, column to value.`);
    for (const name of laterKeys) {
      const policy = String(c.columns?.[name] ?? c.policy ?? "OFFER");
      if (name === String(c.key)) error("BAD_CONTENT", `${where}: whenAddedLater can't set the key column "${name}"; it never changes.`);
      else if (shipped.has(name) && policy !== "ADD") error("BAD_CONTENT", `${where}: whenAddedLater sets "${name}", whose policy is ${policy}. A column the rows also have takes policy ADD.`);
    }
    const keys = (c.rows ?? []).map((row) => String(row[c.key] ?? "").trim());
    if (keys.includes("")) error("BAD_CONTENT", `${where}: every row needs "${String(c.key)}".`);
    const twice = keys.find((k, i) => k && keys.indexOf(k) !== i);
    if (twice !== void 0) error("BAD_CONTENT", `${where} has two rows with ${String(c.key)} "${twice}".`);
  }
  for (const name of secretNames) {
    if (input.localSecrets === null) warn("NO_LOCAL_SECRET", `SecretRef "${name}": there is no .env.test, so nothing checks its value here. The deploy needs it in the tenant.`);
    else if (!input.localSecrets.includes(name)) error("MISSING_SECRET", `SecretRef "${name}" has no value in .env.test.`);
  }
  const declared = m.variables ?? {};
  if (input.variables) {
    for (const name of Object.keys(declared)) {
      const v = declared[name];
      if (v.required && !(name in input.variables) && (v.defaultValue === void 0 || v.defaultValue === null)) error("MISSING_VARIABLE", `Variable "${name}" is required, and the stage doesn't set it.`);
    }
  }
  const text = JSON.stringify({ resources: res, apps: m.apps, permissions: m.permissions });
  for (const v of new Set(matchAll(VARIABLE, text).map((x) => x[1]))) {
    if (!(v in declared) && !/^(user|principal)\./.test(v)) warn("UNDECLARED_VARIABLE", `{{${v}}} is used, but no variable by that name is declared, so it stays as text.`);
  }
  const p = m.permissions ?? {};
  const tableOk = (where, table, rules) => {
    if (kindOf.get(table) !== "tables") {
      error("UNDECLARED_TABLE", `${where}: "${table}" is not a project table.`);
      return;
    }
    const names2 = new Set((columnsOf.get(table) ?? []).map((c) => String(c.columnName ?? c.name)));
    for (const r of rules ?? []) if (!names2.has(String(r.columnName))) error("BAD_COLUMN", `${where}: column "${String(r.columnName)}" is not on table "${table}".`);
  };
  const predicateOk = (where, v) => {
    try {
      normalizePredicate(v, where);
    } catch (e) {
      error("BAD_PREDICATE", e.message);
    }
  };
  const roles = new Set((p.roles ?? []).map((r) => String(r.logicalId)));
  for (const t of p.roleOnlyTables ?? []) names("roleOnlyTables", "tables", "table", [t]);
  for (const r of p.roles ?? []) {
    if (r.members) {
      const where = `Role "${String(r.logicalId)}": members`;
      names(where, "tables", "table", [r.members.table]);
      hasColumns(where, String(r.members.table), [r.members.emailColumn, ...(r.members.where ?? []).map((c) => c.column)].map(String));
      if (!(r.members.where ?? []).length) error("BAD_ROLE", `${where} need a where, such as the column that names the role.`);
      if (!(p.roleOnlyTables ?? []).includes(r.members.table)) error("BAD_ROLE", `${where} come from "${String(r.members.table)}", so make it roleOnly. Otherwise anyone who can write to it could give themselves the role.`);
    }
    for (const tp of r.tablePolicies ?? []) {
      tableOk(`Role "${String(r.logicalId)}"`, String(tp.table), tp.columnRules);
      predicateOk(`Role "${String(r.logicalId)}"`, tp.rowPredicate);
    }
  }
  const teamNames = /* @__PURE__ */ new Map();
  for (const t of p.teams ?? []) {
    const id = String(t.logicalId);
    const name = typeof t.name === "string" ? t.name.trim() : "";
    if (!name) error("BAD_TEAM", `Team "${id}" needs a name.`);
    else if (teamNames.has(name.toLowerCase())) error("BAD_TEAM", `Teams "${teamNames.get(name.toLowerCase())}" and "${id}" are both named "${name}". Roles and grants name a team by its name, so each needs its own.`);
    else teamNames.set(name.toLowerCase(), id);
    if (t.managedBy !== void 0 && kindOf.get(String(t.managedBy)) !== "teams") error("BAD_REFERENCE", `Team "${id}": managedBy names "${String(t.managedBy)}", which isn't a project team.`);
    for (const e of Array.isArray(t.leads) ? t.leads : []) {
      if (typeof e !== "string" || !/^[^@\s]+@[^@\s]+$/.test(e.trim())) error("BAD_TEAM", `Team "${id}": leads lists "${String(e)}", which isn't an email address.`);
    }
    if (t.directory !== void 0) {
      const sides = ["members", "leads"].filter((side) => t.directory?.[side] !== void 0);
      const values = (side) => ["departments", "titles"].flatMap((f) => Array.isArray(t.directory?.[side]?.[f]) ? t.directory[side][f] : []);
      if (!sides.length) error("BAD_TEAM", `Team "${id}": a directory rule needs at least one department or title, for members or for leads.`);
      for (const side of sides) if (!values(side).some((v) => typeof v === "string" && v.trim())) error("BAD_TEAM", `Team "${id}": directory ${side} names no department or title.`);
    }
    if (!(Array.isArray(t.leads) && t.leads.length) && t.managedBy === void 0 && t.directory?.leads === void 0) {
      error("BAD_TEAM", `Team "${id}" would have nobody to run it: give it leads (company members' emails), a managedBy team, or a directory rule with a leads side.`);
    }
  }
  for (const rls of p.rowLevelSecurity ?? []) {
    if (!roles.has(String(rls.role))) error("BAD_REFERENCE", `rowLevelSecurity names role "${String(rls.role)}", which is not in permissions.roles.`);
    tableOk(`Row security on "${String(rls.table)}"`, String(rls.table), rls.columnRules);
    predicateOk(`Row security on "${String(rls.table)}"`, rls.rowPredicate);
  }
  for (const g of p.grants ?? []) {
    const kind = kindOf.get(String(g.resource));
    if (!kind || kind === "roles" || kind === "teams") error("BAD_REFERENCE", `A grant names "${String(g.resource)}", which is not a project resource.`);
    else if (["content", "upgradeSteps", "liveCounts", "changeLogs", "bucketFeeds", "checks", "uploadTables", "notifyTargets", "metrics", "alarms"].includes(kind)) error("BAD_GRANT", `A grant names "${String(g.resource)}" (${kind}), which has no sharing. Grants can name types, secretRefs, appKeys, phoneNumbers and workQueues among the project's other resources.`);
    const level = String(g.level).toUpperCase();
    if (!LEVELS.includes(level)) error("BAD_GRANT", `Unknown level "${String(g.level)}": use VIEW, USE, EDIT or ADMIN, or REVEAL on a secretRef.`);
    else if (kind === "secretRefs" && !["VIEW", "READ", "USE", "WRITE", "REVEAL"].includes(level)) error("BAD_GRANT", `Grant on "${String(g.resource)}": Secrets are shared for use: give USE, or REVEAL on a secret marked revealable. Manage a secret in Autessa.`);
    else if (kind === "appKeys" && !["VIEW", "READ", "USE", "WRITE"].includes(level)) error("BAD_GRANT", `Grant on "${String(g.resource)}": App keys are use-only: give USE. Nobody can view, rotate or widen a key through a grant.`);
    else if (kind !== "secretRefs" && kind !== "appKeys" && level === "REVEAL") error("BAD_GRANT", `Grant on "${String(g.resource)}": REVEAL is only for secretRefs.`);
  }
  for (const k of p.apiKeyScopes ?? []) {
    for (const ref of k.resources ?? []) {
      if (!["tables", "tools", "agents", "managers", "webhooks"].includes(kindOf.get(String(ref)) ?? "")) error("BAD_REFERENCE", `apiKeyScopes "${String(k.keyName)}": "${String(ref)}" is not a project table, tool, agent, manager or webhook.`);
    }
  }
  for (const f of m.firewallPolicies ?? []) {
    if (kindOf.get(String(f.agent)) !== "agents") error("BAD_REFERENCE", `firewallPolicies: "${String(f.agent)}" is not a project agent.`);
  }
  for (const a of m.apps ?? []) {
    const id = String(a.logicalId);
    if (!a.name) error("BAD_APP", `App "${id}" needs a name.`);
    if (a.entry && !(a.files ?? []).some((f) => f.path === a.entry)) error("BAD_APP", `App "${id}": entry "${String(a.entry)}" is not one of its files.`);
    const mode = String(a.auth?.mode ?? "");
    if (mode === "AUTH_CODE") error("BAD_APP", `App "${id}": AUTH_CODE would put the code in the project. Use CUSTOM_AUTH or TOKEN.`);
    if (["PUBLIC", "CUSTOM_AUTH", "TOKEN"].includes(mode) && !a.auth?.publicSlug) error("BAD_APP", `App "${id}": auth.publicSlug is required for ${mode}.`);
    if (a.grants !== void 0 && a.grants !== null) {
      const g = a.grants;
      if (mode === "COMPANY_MEMBERS") error("BAD_APP_GRANT", `App "${id}": a COMPANY_MEMBERS app acts as each viewer, so grants don't apply. Remove grants, or use another auth mode.`);
      for (const k of Object.keys(g)) if (!["tools", "agents", "managers", "tables"].includes(k)) error("BAD_APP_GRANT", `App "${id}": grants has no "${k}". It takes tools, agents, managers and tables.`);
      const named = (list, kind, label) => {
        for (const ref of Array.isArray(list) ? list : []) {
          if (kindOf.get(String(ref)) !== kind) error("BAD_APP_GRANT", `App "${id}": grants.${label} names "${String(ref)}", which is not a ${label.slice(0, -1)} in the project.`);
        }
      };
      named(g.tools, "tools", "tools");
      named(g.agents, "agents", "agents");
      named(g.managers, "managers", "managers");
      for (const t of Array.isArray(g.tables) ? g.tables : []) {
        if (kindOf.get(String(t?.table)) !== "tables") error("BAD_APP_GRANT", `App "${id}": grants.tables names "${String(t?.table)}", which is not a table in the project.`);
        const ops = Array.isArray(t?.operations) ? t.operations : [];
        if (!ops.length) error("BAD_APP_GRANT", `App "${id}": grants.tables entry "${String(t?.table)}" needs operations (READ, WRITE or DELETE).`);
        for (const o of ops) if (!["READ", "WRITE", "DELETE"].includes(String(o))) error("BAD_APP_GRANT", `App "${id}": "${String(o)}" is not a table operation. Use READ, WRITE or DELETE.`);
      }
    }
    for (const f of a.files ?? []) {
      const text2 = input.appText?.[String(f.hash)];
      if (text2 !== void 0) checkRefs(`App "${id}", file ${String(f.path)},`, text2);
    }
  }
  return { errors, warnings, counts };
}
function formatChecks(r) {
  const lines = [];
  const parts = Object.keys(r.counts).filter((k) => r.counts[k]).map((k) => `${r.counts[k]} ${k}`);
  lines.push(`Would deploy: ${parts.join(", ") || "nothing"}`);
  for (const w of r.warnings) lines.push(`  note   ${w.message}`);
  for (const e of r.errors) lines.push(`  ERROR  [${e.code}] ${e.message}`);
  lines.push("", r.errors.length ? `${r.errors.length} problem${r.errors.length === 1 ? "" : "s"} to fix before deploying.` : "Ready to deploy.");
  return lines.join("\n");
}

// src/harness/core/session.ts
init_cjs_shims();
function defaultActors(b) {
  const roles = [...b.roles.keys()].map((r) => ({ id: `role:${r}`, label: String(b.roles.get(r).name ?? r), group: "Roles", as: r }));
  const teams = [...b.teams.keys()].map((t) => ({ id: `team:${t}`, label: String(b.teams.get(t).name ?? t), group: "Teams", as: { teams: [String(b.teams.get(t).name ?? t)] } }));
  return [{ id: "owner", label: "Table owner (sees everything)", as: null }, ...roles, ...teams];
}
function applyDevDoc(b, doc) {
  if (doc?.clock !== void 0) b.setClock(doc.clock);
  if (doc?.bank !== void 0) b.setBank(doc.bank);
  for (const t of Object.keys(doc?.seed ?? {})) b.seed(t, doc.seed[t]);
  for (const step2 of doc?.run ?? []) {
    const r = b.run(String(step2.tool), step2.inputs ?? {}, step2.as === void 0 ? {} : { as: step2.as });
    if (!r.ok) throw new Error(`Dev seed: ${String(step2.tool)} failed: ${r.error}`);
  }
  return doc?.actors ?? defaultActors(b);
}
var Session = class {
  constructor(input, host) {
    this.host = host;
    this.backend = new Backend(input, host);
  }
  host;
  backend;
  results = [];
  devStates = /* @__PURE__ */ new Map();
  actors = [];
  /** `method` and a JSON array of arguments. Returns `{result}` or `{error}` as JSON. */
  call(method, argsJson) {
    try {
      const a = JSON.parse(argsJson || "[]");
      const result = this.dispatch(method, a);
      return JSON.stringify({ result: result === void 0 ? null : result });
    } catch (e) {
      return JSON.stringify({ error: e?.message ?? String(e) });
    }
  }
  dispatch(method, a) {
    const b = this.backend;
    switch (method) {
      case "version":
        return HARNESS_VERSION;
      case "seed":
        return b.seed(a[0], a[1]);
      case "rows":
        return b.rows(a[0], a[1] ?? {});
      case "run":
        return b.run(a[0], a[1] ?? {}, a[2] ?? {});
      case "stub":
        return b.stub(a[0]);
      case "clearStubs":
        return b.clearStubs();
      case "calls":
        return b.calls(a[0] ?? void 0);
      case "clearCalls":
        return b.clearCalls();
      case "setClock":
        return b.setClock(a[0]);
      case "advance":
        return b.advance(a[0]);
      case "now":
        return b.isoNow();
      case "snapshot":
        return b.snapshot();
      case "changes":
        return b.changes();
      case "reset":
        return b.reset();
      case "problems":
        return b.problems;
      case "agentInfo":
        return b.agentRunner.info(String(a[0]));
      case "agentStart":
        return b.agentStart(String(a[0]), String(a[1] ?? ""), a[2] ?? {});
      case "agentStep":
        return b.agentStep(String(a[0]), a[1]);
      // One whole turn: {conversationId, reply, blocked, stopReason, error, errorCategory, toolCalls, turns, logs}.
      // Model turns go through the host's modelTurn (the Node runner has one when a key is set).
      case "chat":
        return b.agentRunner.chat(String(a[0]), String(a[1] ?? ""), a[2] ?? {});
      case "runAgent":
        return b.runAgent(String(a[0]), String(a[1] ?? ""), a[2] ?? {});
      case "runCases": {
        const r = runCaseFile(b, a[0], String(a[1]), a[2] ?? void 0);
        this.results.push(r);
        return r;
      }
      case "report":
        return { text: formatReport(this.results), passed: allPassed(this.results) };
      case "check": {
        const r = checkManifest({ ...a[0], parse: (s) => this.host.parseScript(s) });
        return { ...r, text: formatChecks(r) };
      }
      case "devInit": {
        this.actors = applyDevDoc(b, a[0]);
        const seeded = b.store.dump();
        const clock = b.now();
        for (const app of a[1]) {
          const actors = this.actors.filter((x) => !x.apps || x.apps.includes(app));
          this.devStates.set(app, {
            actors,
            actorId: actors[0]?.id ?? "",
            reset: () => {
              b.store.restore(seeded);
              b.setClock(clock);
              b.clearCalls();
            }
          });
        }
        return null;
      }
      case "devHttp":
        return handleHttp(b, this.devStates.get(String(a[0])), a[1], a[2], a[3] ?? "");
      case "devPage":
        return withDevBar(String(a[0]));
      case "devLibrary":
        return { marker: DEV_LIBRARY_MARKER, files: devLibrary(a[0]) };
      default:
        throw new Error(`Unknown local runner method ${method}.`);
    }
  }
};

// src/harness/models.ts
init_cjs_shims();
var import_node_child_process2 = require("child_process");

// ../core/dist/index.js
init_cjs_shims();
var DEVELOPER_KEY_URL = "https://builder.autessa.com/get-api-key";
var DEVELOPER_COVERS = "Developer keys (from Get a free API key) cover the firewall, SecurePass, evals, synthetic data, agent tools (messaging, approvals, MCP tools), RAG (tables and Drive) and agents. Made by a company admin, they also cover phone and running agents on Autessa's models";
var DEVELOPER_NEED = `${DEVELOPER_COVERS}. Get one at ${DEVELOPER_KEY_URL}, or create a key in Settings > API keys that is allowed to use this feature`;
var SET_API_KEY = "Set it as AUTESSA_API_KEY, or pass { apiKey } to the client.";
var SET_DEPLOY_KEY = "Set it in the environment variable the stage's deployKeyEnv names (or AUTESSA_DEPLOY_KEY).";
function developer(prefix, feature, action) {
  return { prefix, feature, action, key: "developer", need: DEVELOPER_NEED, setIn: SET_API_KEY };
}
function shared(prefix, feature, action, item, items) {
  const need = `Use a developer key from ${DEVELOPER_KEY_URL}. It acts as you, so it reaches only the ${items} you can open: ask whoever owns this ${item} to share it with you, or ask a company admin. Older free keys don't reach ${items}, so create a new one`;
  return { prefix, feature, action, key: "developer", need, setIn: SET_API_KEY };
}
function admin(prefix, feature, action, permission, setIn = SET_API_KEY, extra = "") {
  const need = `Use a developer key from ${DEVELOPER_KEY_URL} made by a company admin (you are one in the company you get when you sign up). Otherwise ask a company admin to create the key, or to give it the ${permission} permission in Settings > API keys${extra}`;
  return { prefix, feature, action, key: "developer", need, setIn };
}
var KEY_REQUIREMENTS = [
  developer("/clients/aaf/", "Firewall", "use the firewall"),
  developer("/clients/call-redaction/", "SecurePass (redact)", "redact calls"),
  developer("/clients/evaluations/", "Evals", "run evals"),
  developer("/clients/synthetic-data/", "Synthetic data (synth)", "generate synthetic data"),
  developer("/clients/agent-tools/", "Agent tools (messaging, approvals, MCP tools)", "run agent tools"),
  shared("/clients/autessadb/", "RAG (tables)", "search or read this table", "table", "tables"),
  shared("/clients/autessadb-drive/", "RAG (Drive)", "read this Drive", "Drive", "Drives"),
  shared("/clients/agents/", "Agents", "talk to this agent", "agent", "agents"),
  admin(
    "/clients/agents/model-turn",
    "Autessa CDK (chat and dev on Autessa's models)",
    "run agents on Autessa's models",
    '"Run agents locally"',
    "Set an API key as AUTESSA_API_KEY, or a deploy key as AUTESSA_DEPLOY_KEY.",
    '. A deploy key with "Run agents locally" also works'
  ),
  admin("/clients/phone/", "Phone", "manage phone numbers", "Phone numbers"),
  {
    prefix: "/clients/cards/",
    feature: "Agent Cards",
    action: "pay with Agent Cards",
    key: "api",
    need: 'Agent Cards needs an API key a company admin creates in Settings > API keys with "Pay with Agent Cards" turned on, and a card bound to that key in Agent Cards',
    setIn: SET_API_KEY
  },
  {
    prefix: "/clients/deploy/",
    feature: "Autessa CDK",
    action: "do this deploy step",
    key: "deploy",
    need: 'The CDK uses deploy keys, which a company admin creates in Settings > Deploy keys. diff needs "Preview changes", deploy needs "Deploy", chat --stage needs "Chat with agents from your machine", and publish needs "Publish to Marketplace"',
    setIn: SET_DEPLOY_KEY
  }
];
function keyRequirementFor(path) {
  if (!path) return void 0;
  const p = path.split("?")[0];
  let best;
  for (const r of KEY_REQUIREMENTS) {
    const hit = p.startsWith(r.prefix) || p === r.prefix.replace(/\/$/, "");
    if (hit && (!best || r.prefix.length > best.prefix.length)) best = r;
  }
  return best;
}
function keyHintFor(path, reason = "reach", serverMessage) {
  const r = keyRequirementFor(path);
  if (!r) return void 0;
  const item = reason === "reach" ? deniedItem(serverMessage) : void 0;
  if (item) {
    return `This key can reach ${r.feature}, but isn't allowed to use this ${item}. Ask whoever owns it to share it with you, or ask a company admin to give the key access in Settings > API keys.`;
  }
  const lead = reason === "missing" ? `${r.feature} needs a key.` : `This key can't ${r.action} (${r.feature}).`;
  return `${lead} ${r.need}. ${r.setIn}`;
}
function deniedItem(serverMessage) {
  const m = /\b(?:this|that) (tool|table|drive|agent|file|folder|row|app)\b/i.exec(serverMessage ?? "");
  return m ? m[1].toLowerCase() === "drive" ? "Drive" : m[1].toLowerCase() : void 0;
}
var AutessaError = class extends Error {
  /** HTTP status. 0 when the request never got a response (network error or timeout). */
  status;
  /** Machine-readable code, for example `invalid_api_key` or `NAME_CONFLICT`. */
  code;
  /** The `X-Request-Id` response header, when the server sent one. Quote it to support. */
  requestId;
  /** Extra machine-readable facts, such as the original error list. */
  details;
  /** A plain-language suggestion for fixing the problem, when there is one. */
  hint;
  constructor(init) {
    super(init.message);
    this.name = new.target.name;
    this.status = init.status;
    this.code = init.code;
    this.requestId = init.requestId;
    this.details = init.details;
    this.hint = init.hint;
  }
  toJSON() {
    return {
      status: this.status,
      code: this.code,
      message: this.message,
      requestId: this.requestId,
      details: this.details,
      hint: this.hint
    };
  }
};
var AuthError = class extends AutessaError {
};
var PermissionError = class extends AutessaError {
};
var NotFoundError = class extends AutessaError {
};
var ValidationError = class extends AutessaError {
};
var RateLimitError = class extends AutessaError {
  /** How long the server asked us to wait, in milliseconds. */
  retryAfterMs;
  constructor(init) {
    super(init);
    this.retryAfterMs = init.retryAfterMs;
  }
};
var BUDGET_HINT = "This account is out of credit. Add credit to the account, then try again.";
var BudgetError = class extends AutessaError {
};
var ServerError = class extends AutessaError {
};
var ConnectionError = class extends AutessaError {
};
var TimeoutError = class extends AutessaError {
};
var DEFAULT_CODES = {
  400: "bad_request",
  402: "BUDGET_EXCEEDED",
  401: "unauthorized",
  403: "forbidden",
  404: "not_found",
  409: "conflict",
  422: "unprocessable",
  429: "rate_limited"
};
var ENVELOPE_KEYS = /* @__PURE__ */ new Set(["error", "errors", "errorCode", "errorMessage", "code", "message", "hint", "status", "path", "timestamp", "deprecationWarnings", "sessionToken", "exception"]);
function isRecord(v) {
  return typeof v === "object" && v !== null && !Array.isArray(v);
}
function str(v) {
  return typeof v === "string" && v.length > 0 ? v : void 0;
}
function messageOf(item) {
  if (typeof item === "string") return item;
  if (isRecord(item)) return str(item["message"]) ?? str(item["errorMessage"]) ?? JSON.stringify(item);
  return void 0;
}
function isAutessaErrorBody(body) {
  if (!isRecord(body)) return false;
  const errors = body["errors"];
  if (Array.isArray(errors) && errors.length > 0) return true;
  if (typeof body["errorCode"] === "string" || typeof body["errorMessage"] === "string") return true;
  const nested = body["error"];
  return isRecord(nested) || typeof nested === "string";
}
function toAutessaError(ctx) {
  const { status, body } = ctx;
  let code;
  let message;
  let hint;
  let details;
  if (isRecord(body)) {
    const nested = body["error"];
    if (isRecord(nested)) {
      code = str(nested["code"]);
      message = str(nested["message"]);
      hint = str(nested["hint"]);
      if (isRecord(nested["details"])) details = { ...nested["details"] };
    } else if (typeof nested === "string" && !message) {
      message = str(body["message"]) ?? nested;
    }
    code = code ?? str(body["errorCode"]) ?? str(body["code"]);
    message = message ?? str(body["errorMessage"]);
    const errors = body["errors"];
    if (Array.isArray(errors) && errors.length > 0) {
      const msgs = errors.map(messageOf).filter((m) => !!m);
      message = message ?? msgs.join("; ");
      details = { ...details ?? {}, errors };
    }
    message = message ?? str(body["message"]);
    hint = hint ?? str(body["hint"]);
    const extras = {};
    for (const [k, v] of Object.entries(body)) if (!ENVELOPE_KEYS.has(k)) extras[k] = v;
    if (Object.keys(extras).length > 0) details = { ...extras, ...details ?? {} };
  } else if (typeof body === "string" && body.trim()) {
    message = body.trim().slice(0, 2e3);
  }
  if (status === 401 && /invalid api key/i.test(message ?? "")) code = code ?? "invalid_api_key";
  if ((status === 401 || status === 403) && isAutessaErrorBody(body)) {
    hint = hint ?? keyHintFor(ctx.path, "reach", status === 403 ? message : void 0);
  }
  if (status === 402) hint = BUDGET_HINT;
  const init = {
    status,
    code: code ?? DEFAULT_CODES[status] ?? (status >= 500 ? "server_error" : `http_${status}`),
    message: message ?? `Request failed with status ${status}`,
    requestId: ctx.requestId,
    details,
    hint
  };
  if (status === 401) return new AuthError(init);
  if (status === 402) return new BudgetError(init);
  if (status === 403) return new PermissionError(init);
  if (status === 404) return new NotFoundError(init);
  if (status === 400 || status === 422) return new ValidationError(init);
  if (status === 429) return new RateLimitError({ ...init, retryAfterMs: ctx.retryAfterMs });
  if (status >= 500) return new ServerError(init);
  return new AutessaError(init);
}
function env(name) {
  const proc = globalThis.process;
  const value = proc?.env?.[name];
  return value === void 0 || value === "" ? void 0 : value;
}
var cachedCrypto;
async function webCrypto() {
  if (cachedCrypto) return cachedCrypto;
  const g = globalThis.crypto;
  if (g?.subtle) {
    cachedCrypto = g;
    return g;
  }
  const mod = await import(
    /* webpackIgnore: true */
    "crypto"
  );
  cachedCrypto = mod.webcrypto;
  return cachedCrypto;
}
async function randomUUID() {
  const c = await webCrypto();
  if (typeof c.randomUUID === "function") return c.randomUUID();
  const b = c.getRandomValues(new Uint8Array(16));
  b[6] = b[6] & 15 | 64;
  b[8] = b[8] & 63 | 128;
  const h = Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
}
function sleep(ms, signal) {
  return new Promise((resolve5, reject) => {
    if (signal?.aborted) {
      reject(signal.reason ?? new Error("Aborted"));
      return;
    }
    const t = setTimeout(() => {
      signal?.removeEventListener("abort", onAbort);
      resolve5();
    }, ms);
    const onAbort = () => {
      clearTimeout(t);
      reject(signal?.reason ?? new Error("Aborted"));
    };
    signal?.addEventListener("abort", onAbort, { once: true });
  });
}
var EXTRA_HEADERS_ENV = "AUTESSA_EXTRA_HEADERS";
var EXAMPLE = '{"X-Example": "value"}';
var NAME = /^[A-Za-z0-9!#$%&'*+.^_`|~-]+$/;
var VALUE = /^[\x21-\x7e](?:[\x20-\x7e\t]*[\x21-\x7e])?$/;
var RESERVED2 = /* @__PURE__ */ new Set([
  "authorization",
  "connection",
  "content-length",
  "content-type",
  "expect",
  "host",
  "idempotency-key",
  "keep-alive",
  "proxy-authorization",
  "proxy-connection",
  "te",
  "trailer",
  "transfer-encoding",
  "upgrade",
  "x-autessa-api-key"
]);
function invalid(message) {
  return new AutessaError({ status: 0, code: "invalid_headers", message });
}
function check(headers, source) {
  if (typeof headers !== "object" || headers === null || Array.isArray(headers)) {
    throw invalid(`${source} must be an object of header names to values, like ${EXAMPLE}.`);
  }
  const out = {};
  const seen = /* @__PURE__ */ new Set();
  for (const [name, value] of Object.entries(headers)) {
    const lower = name.toLowerCase();
    if (!NAME.test(name)) throw invalid(`${source} has a name that is not a valid header name.`);
    if (RESERVED2.has(lower) || lower.startsWith("sec-")) throw invalid(`${source} can't set ${name}.`);
    if (seen.has(lower)) throw invalid(`${source} sets ${name} twice.`);
    if (typeof value !== "string" || !VALUE.test(value)) {
      throw invalid(`${source}: the value of ${name} must be plain ASCII text on one line, with no space at either end.`);
    }
    seen.add(lower);
    out[name] = value;
  }
  return out;
}
function extraHeadersFromEnv(environment) {
  const text = (environment ? environment[EXTRA_HEADERS_ENV] : env(EXTRA_HEADERS_ENV))?.trim();
  if (!text) return {};
  let parsed;
  try {
    parsed = JSON.parse(text);
  } catch {
    throw invalid(`${EXTRA_HEADERS_ENV} must be a JSON object of header names to values, like ${EXAMPLE}.`);
  }
  return check(parsed, EXTRA_HEADERS_ENV);
}
function resolveExtraHeaders(option) {
  return mergeHeaders(extraHeadersFromEnv(), check(option ?? {}, "The headers option"));
}
function mergeHeaders(...sets) {
  const merged = /* @__PURE__ */ new Map();
  for (const set of sets) {
    for (const [name, value] of Object.entries(set)) merged.set(name.toLowerCase(), [name, value]);
  }
  return Object.fromEntries(merged.values());
}
var VERSION = "0.4.0";
var ITEM_KEYS = ["items", "jobs", "rows", "results", "matches", "files", "events", "tools", "numbers"];
function itemsOf(body, key) {
  if (key) return Array.isArray(body[key]) ? body[key] : [];
  for (const k of ITEM_KEYS) if (Array.isArray(body[k])) return body[k];
  return [];
}
function detectStyle(body, method) {
  if ("nextCursor" in body || "hasMore" in body) {
    return method === "GET" ? { kind: "cursor" } : { kind: "bodyCursor" };
  }
  if ("next" in body) return { kind: "after" };
  if ("totalCount" in body || "pageSize" in body) return { kind: "page" };
  return { kind: "cursor" };
}
var Paginator = class {
  constructor(client, opts, style) {
    this.client = client;
    this.opts = opts;
    this.style = style;
  }
  client;
  opts;
  style;
  async *pages() {
    let style = this.style;
    let query = { ...this.opts.query ?? {} };
    let body = this.opts.body !== void 0 ? { ...this.opts.body } : void 0;
    let page = 0;
    const seen = /* @__PURE__ */ new Set();
    if (style?.kind === "page") {
      page = Number(query["page"] ?? style.firstPage ?? 0);
      query["page"] = page;
      if (style.pageSize && query["pageSize"] === void 0) query["pageSize"] = style.pageSize;
    }
    for (; ; ) {
      const res = await this.client.request({ ...this.opts, query, ...body ? { body } : {} }) ?? {};
      style = style ?? detectStyle(res, this.opts.method);
      const items = itemsOf(res, style.itemsKey);
      yield { items, body: res };
      let token;
      switch (style.kind) {
        case "cursor":
        case "bodyCursor": {
          const next = res["nextCursor"];
          const more = res["hasMore"];
          if (typeof next !== "string" || !next || more === false) return;
          token = next;
          if (style.kind === "cursor") query = { ...query, cursor: next };
          else body = { ...body ?? {}, cursor: next };
          break;
        }
        case "after": {
          const next = res["next"];
          if (typeof next !== "string" || !next) return;
          token = next;
          query = { ...query, after: next };
          break;
        }
        case "page": {
          if (items.length === 0) return;
          const first = style.firstPage ?? 0;
          const current = Number(res["page"] ?? query["page"] ?? first);
          const size = Number(res["pageSize"] ?? query["pageSize"] ?? items.length);
          const total = res["totalCount"];
          if (typeof total === "number" && (current - first + 1) * size >= total) return;
          if (typeof total !== "number" && items.length < size) return;
          page = current + 1;
          token = String(page);
          query = { ...query, page };
          break;
        }
      }
      if (token !== void 0) {
        if (seen.has(token)) return;
        seen.add(token);
      }
    }
  }
  async *[Symbol.asyncIterator]() {
    for await (const page of this.pages()) {
      for (const item of page.items) yield item;
    }
  }
  /** Collects items into an array, stopping after `max` items (default: all). */
  async toArray(options = {}) {
    const out = [];
    for await (const item of this) {
      out.push(item);
      if (options.max !== void 0 && out.length >= options.max) break;
    }
    return out;
  }
};
var DEFAULT_BASE_URL = "https://api.autessa.com";
var DEFAULT_TIMEOUT_MS = 3e4;
var DEFAULT_MAX_ATTEMPTS = 5;
var RETRY_STATUSES = /* @__PURE__ */ new Set([429, 502, 503, 504]);
var MAX_RETRY_AFTER_MS = 6e4;
var RESOURCE_ID_PREFIXES = [
  ["/clients/autessadb-drive/", ["tableId", "driveId"]],
  ["/clients/autessadb/", ["tableId"]],
  ["/clients/agents/", ["agentId"]]
];
function resourceIdFor(path, body) {
  if (typeof body !== "object" || body === null) return void 0;
  for (const [prefix, keys] of RESOURCE_ID_PREFIXES) {
    if (!path.startsWith(prefix)) continue;
    for (const k of keys) {
      const v = body[k];
      if (typeof v === "string" || typeof v === "number") return String(v);
    }
    return void 0;
  }
  return void 0;
}
function parseRetryAfter(value) {
  if (!value) return void 0;
  const secs = Number(value);
  if (Number.isFinite(secs)) return Math.max(0, secs * 1e3);
  const at = Date.parse(value);
  if (Number.isFinite(at)) return Math.max(0, at - Date.now());
  return void 0;
}
var AutessaClient = class _AutessaClient {
  baseUrl;
  timeoutMs;
  maxAttempts;
  feature;
  apiKey;
  baseDelayMs;
  maxDelayMs;
  extraHeaders;
  fetchImpl;
  sleepImpl;
  constructor(options = {}) {
    this.apiKey = options.apiKey ?? env("AUTESSA_API_KEY");
    this.baseUrl = (options.baseUrl ?? env("AUTESSA_BASE_URL") ?? DEFAULT_BASE_URL).replace(/\/+$/, "");
    this.timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS;
    this.maxAttempts = Math.max(1, options.maxAttempts ?? DEFAULT_MAX_ATTEMPTS);
    this.baseDelayMs = options.retry?.baseDelayMs ?? 500;
    this.maxDelayMs = options.retry?.maxDelayMs ?? 8e3;
    this.feature = options.feature;
    this.extraHeaders = resolveExtraHeaders(options.headers);
    this.fetchImpl = options.fetch;
    this.sleepImpl = options.sleep ? (ms) => options.sleep(ms) : sleep;
  }
  /** The User-Agent this client sends. */
  get userAgent() {
    return `autessa-js/${VERSION}${this.feature ? ` (${this.feature})` : ""}`;
  }
  /** True when a key was given or found in the environment. */
  get hasApiKey() {
    return !!this.apiKey;
  }
  /** A copy of this client for another feature (same key, base URL and retry settings). */
  withFeature(feature) {
    const c = Object.create(_AutessaClient.prototype);
    Object.assign(c, this, { feature });
    return c;
  }
  buildUrl(path, query) {
    const url = new URL(this.baseUrl + (path.startsWith("/") ? path : `/${path}`));
    for (const [k, v] of Object.entries(query ?? {})) {
      if (v === void 0 || v === null) continue;
      url.searchParams.set(k, Array.isArray(v) ? v.join(",") : String(v));
    }
    return url.toString();
  }
  backoff(attempt) {
    const exp = Math.min(this.maxDelayMs, this.baseDelayMs * 2 ** (attempt - 1));
    return Math.floor(exp / 2 + Math.random() * (exp / 2));
  }
  /** Sends one request with retries and returns the parsed body. Throws AutessaError on failure. */
  async request(opts) {
    if (!this.apiKey) {
      throw new AuthError({
        status: 401,
        code: "missing_api_key",
        message: "No API key. Set AUTESSA_API_KEY or pass { apiKey } to the client.",
        hint: keyHintFor(opts.path, "missing")
      });
    }
    const fetchFn = this.fetchImpl ?? globalThis.fetch;
    if (typeof fetchFn !== "function") {
      throw new AutessaError({ status: 0, code: "no_fetch", message: "No fetch available. Pass { fetch } to the client." });
    }
    const method = opts.method;
    const query = { ...opts.query ?? {} };
    const resourceId = opts.resourceId ?? resourceIdFor(opts.path, opts.body);
    if (resourceId !== void 0 && query["resourceId"] === void 0) query["resourceId"] = resourceId;
    const url = this.buildUrl(opts.path, query);
    const headers = mergeHeaders(
      { Accept: "application/json", "User-Agent": this.userAgent },
      this.extraHeaders,
      opts.headers ?? {},
      { Authorization: this.apiKey }
    );
    let body;
    if (opts.rawBody !== void 0) {
      body = opts.rawBody;
      if (opts.contentType) headers["Content-Type"] = opts.contentType;
    } else if (opts.body !== void 0) {
      body = JSON.stringify(opts.body);
      headers["Content-Type"] = "application/json";
    }
    if (method === "POST" || method === "PATCH") {
      const hasKey = Object.keys(headers).some((h) => h.toLowerCase() === "idempotency-key");
      if (!hasKey && opts.idempotencyKey !== false) {
        headers["Idempotency-Key"] = opts.idempotencyKey ?? await randomUUID();
      }
    }
    const retrySafe = method === "GET" || method === "PUT" || method === "DELETE" || Object.keys(headers).some((h) => h.toLowerCase() === "idempotency-key");
    const maxAttempts = Math.max(1, opts.maxAttempts ?? this.maxAttempts);
    const timeoutMs = opts.timeoutMs ?? this.timeoutMs;
    for (let attempt = 1; ; attempt++) {
      const controller = new AbortController();
      const onAbort = () => controller.abort(opts.signal?.reason);
      opts.signal?.addEventListener("abort", onAbort, { once: true });
      let timedOut = false;
      const timer = setTimeout(() => {
        timedOut = true;
        controller.abort();
      }, timeoutMs);
      let res;
      try {
        res = await fetchFn(url, { method, headers, body: body ?? null, signal: controller.signal });
      } catch (err) {
        clearTimeout(timer);
        opts.signal?.removeEventListener("abort", onAbort);
        if (opts.signal?.aborted) throw err;
        const canRetry = retrySafe && attempt < maxAttempts;
        if (canRetry) {
          await this.sleepImpl(this.backoff(attempt), opts.signal);
          continue;
        }
        if (timedOut) {
          throw new TimeoutError({
            status: 0,
            code: "timeout",
            message: `Request timed out after ${timeoutMs} ms (${method} ${opts.path}).`
          });
        }
        throw new ConnectionError({
          status: 0,
          code: "connection_error",
          message: `Could not reach ${this.baseUrl}: ${err?.message ?? String(err)}`
        });
      }
      let payload;
      let readError;
      try {
        payload = await readBody(res, res.ok ? opts.responseType ?? "json" : "json");
      } catch (err) {
        readError = err;
      } finally {
        clearTimeout(timer);
        opts.signal?.removeEventListener("abort", onAbort);
      }
      const requestId = res.headers.get("x-request-id") ?? void 0;
      if (res.ok) {
        if (readError) {
          throw new AutessaError({
            status: res.status,
            code: "invalid_response",
            message: `Could not read the response: ${readError?.message ?? String(readError)}`,
            requestId
          });
        }
        return payload;
      }
      const retryAfterMs = parseRetryAfter(res.headers.get("retry-after"));
      if (RETRY_STATUSES.has(res.status) && retrySafe && attempt < maxAttempts) {
        const wait = retryAfterMs !== void 0 ? Math.min(retryAfterMs, MAX_RETRY_AFTER_MS) : this.backoff(attempt);
        await this.sleepImpl(wait, opts.signal);
        continue;
      }
      throw toAutessaError({ status: res.status, body: payload, requestId, path: opts.path, retryAfterMs });
    }
  }
  get(path, query, extra) {
    return this.request({ ...extra, method: "GET", path, ...query ? { query } : {} });
  }
  post(path, body, extra) {
    return this.request({ ...extra, method: "POST", path, body });
  }
  put(path, body, extra) {
    return this.request({ ...extra, method: "PUT", path, body });
  }
  delete(path, query, extra) {
    return this.request({ ...extra, method: "DELETE", path, ...query ? { query } : {} });
  }
  /**
   * Iterates every item across pages, whichever pagination style the endpoint uses.
   * The style is detected from the first response unless you pass one.
   *
   *   for await (const job of client.paginate({ method: 'GET', path: '/clients/call-redaction/jobs' })) { ... }
   */
  paginate(opts, style) {
    return new Paginator(this, opts, style);
  }
};
async function readBody(res, type) {
  if (type === "auto") type = /json/i.test(res.headers.get("content-type") ?? "") ? "json" : "bytes";
  if (type === "bytes") return new Uint8Array(await res.arrayBuffer());
  const text = await res.text();
  if (type === "text") return text;
  if (!text) return {};
  try {
    return JSON.parse(text);
  } catch {
    if (res.ok) throw new Error("Response was not valid JSON");
    return text;
  }
}

// src/config.ts
init_cjs_shims();
var import_node_fs = require("fs");
var import_node_path = require("path");
var import_node_url = require("url");
var import_node_module2 = require("module");
var import_yaml = __toESM(require_dist(), 1);

// src/constructs.ts
init_cjs_shims();
var PROJECT_BRAND = /* @__PURE__ */ Symbol.for("autessa.sdk.project");
var Project = class {
  [PROJECT_BRAND] = true;
  name;
  description;
  tags;
  byId = /* @__PURE__ */ new Map();
  vars = /* @__PURE__ */ new Map();
  constructor(props) {
    if (!props?.name) throw new Error("Project needs a name.");
    this.name = props.name;
    this.description = props.description;
    this.tags = props.tags;
  }
  /** @internal */
  register(r) {
    if (this.byId.has(r.logicalId)) {
      throw new Error(`Duplicate logicalId "${r.logicalId}". Each resource needs a unique logicalId.`);
    }
    this.byId.set(r.logicalId, r);
  }
  /** @internal */
  registerVariable(v) {
    if (this.vars.has(v.name)) throw new Error(`Duplicate variable "${v.name}".`);
    this.vars.set(v.name, v);
  }
  get resources() {
    return [...this.byId.values()];
  }
  get variables() {
    return [...this.vars.values()];
  }
  find(logicalId) {
    return this.byId.get(logicalId);
  }
  /** Declares a stage variable and returns it. Use `variable.token` (or `${variable}`) in any string. */
  variable(name, props = {}) {
    return new Variable(this, { name, ...props });
  }
};
var Variable = class {
  name;
  props;
  constructor(project, props) {
    if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(props.name)) {
      throw new Error(`"${props.name}" is not a valid variable name. Use letters, digits and "_".`);
    }
    this.name = props.name;
    this.props = props;
    project.registerVariable(this);
  }
  /** The placeholder the server replaces at deploy time with the stage's value: `{{<name>}}`. */
  get token() {
    return `{{${this.name}}}`;
  }
  toString() {
    return this.token;
  }
  toManifest() {
    return {
      ...this.props.description ? { description: this.props.description } : {},
      required: this.props.required ?? this.props.default === void 0,
      ...this.props.default !== void 0 ? { defaultValue: String(this.props.default) } : {}
    };
  }
};
var ROW_SHARED = Object.freeze({ kind: "ROW_SHARE" });

// src/config.ts
var STAGES_FILES = ["autessa.stages.yaml", "autessa.stages.yml"];
var DEFAULT_KEY_ENV = "AUTESSA_DEPLOY_KEY";
async function importConfigFile(file, projectDir) {
  if (/\.m?ts$/.test(file)) {
    const { createJiti: createJiti2 } = await loadJiti(projectDir);
    const alias = selfAlias(projectDir);
    const jiti = createJiti2((0, import_node_url.pathToFileURL)(file).href, { interopDefault: true, moduleCache: false, ...alias ? { alias } : {} });
    return jiti.import(file);
  }
  return import((0, import_node_url.pathToFileURL)(file).href);
}
function selfAlias(projectDir) {
  try {
    (0, import_node_module2.createRequire)((0, import_node_path.join)(projectDir, "package.json")).resolve("@autessa/cdk");
    return void 0;
  } catch {
  }
  let here;
  try {
    here = (0, import_node_path.dirname)((0, import_node_url.fileURLToPath)(importMetaUrl));
  } catch {
    return void 0;
  }
  const entry = [(0, import_node_path.join)(here, "index.ts"), (0, import_node_path.join)(here, "index.js"), (0, import_node_path.join)(here, "index.cjs")].find((f) => (0, import_node_fs.existsSync)(f));
  return entry ? { "@autessa/cdk": entry } : void 0;
}
var nativeImport2 = new Function("u", "return import(u)");
async function loadJiti(projectDir) {
  const req = (0, import_node_module2.createRequire)((0, import_node_path.join)(projectDir, "package.json"));
  const candidates = [];
  try {
    candidates.push(req.resolve("jiti"));
  } catch {
  }
  try {
    candidates.push((0, import_node_module2.createRequire)(req.resolve("@autessa/cdk/package.json")).resolve("jiti"));
  } catch {
  }
  for (const c of candidates) {
    try {
      return await nativeImport2((0, import_node_url.pathToFileURL)(c).href);
    } catch {
    }
  }
  try {
    return await Promise.resolve().then(() => (init_jiti(), jiti_exports));
  } catch {
    throw new Error('Loading autessa.config.ts needs @autessa/cdk installed in the project. Run "npm install --save-dev @autessa/cdk" (or use autessa.yaml).');
  }
}
function checkLimits(limits, where) {
  if (limits === void 0 || limits === null) return;
  const n = limits.maxTools;
  if (n !== void 0 && !(Number.isInteger(n) && n > 0)) throw new Error(`${where}: limits.maxTools must be a whole number above 0, not ${JSON.stringify(n)}.`);
}
function loadStages(projectDir) {
  const file = STAGES_FILES.map((f) => (0, import_node_path.join)((0, import_node_path.resolve)(projectDir), f)).find((p) => (0, import_node_fs.existsSync)(p));
  if (!file) return { stages: [], fanout: [] };
  const doc = (0, import_yaml.parse)((0, import_node_fs.readFileSync)(file, "utf8")) ?? {};
  const stages = Array.isArray(doc.stages) ? doc.stages : [];
  const fanout = Array.isArray(doc.fanout) ? doc.fanout : [];
  for (const s of stages) {
    if (!s?.name || !s.tenant) throw new Error(`Every stage in ${file} needs a name and a tenant.`);
    checkLimits(s.limits, `Stage ${s.name}`);
  }
  for (const f of fanout) {
    if (!f?.name || !Array.isArray(f.tenants) || f.tenants.length === 0) {
      throw new Error(`Every fanout group in ${file} needs a name and a list of tenants.`);
    }
    checkLimits(f.limits, `Fanout group ${f.name}`);
  }
  return { stages, fanout };
}
function resolveTargets(stages, sel) {
  if (sel.stage && sel.fanout) throw new Error("Use --stage or --fanout, not both.");
  if (sel.fanout) {
    const g = stages.fanout.find((f) => f.name === sel.fanout);
    if (!g) throw new Error(`No fanout group "${sel.fanout}" in autessa.stages.yaml. Known: ${stages.fanout.map((f) => f.name).join(", ") || "none"}.`);
    const tenants = sel.tenant ? g.tenants.filter((t) => t === sel.tenant) : g.tenants;
    if (sel.tenant && tenants.length === 0) throw new Error(`Tenant ${sel.tenant} is not in fanout group ${g.name}.`);
    return tenants.map((tenant) => ({
      stage: g.name,
      label: `${g.name}/${tenant}`,
      tenant,
      deployKeyEnv: g.deployKeyEnv ? g.deployKeyEnv.replace(/\{TENANT\}/g, tenant) : `${DEFAULT_KEY_ENV}_${tenant.toUpperCase().replace(/-/g, "_")}`,
      fanout: g.name,
      variables: { ...g.variables ?? {} },
      drift: g.permissions?.drift,
      ...typeof g.allowPhonePurchase === "boolean" ? { allowPhonePurchase: g.allowPhonePurchase } : {},
      ...g.limits?.maxTools ? { maxTools: g.limits.maxTools } : {}
    }));
  }
  if (!sel.stage) {
    const names = stages.stages.map((s2) => s2.name);
    throw new Error(`Pick a stage with --stage${names.length ? ` (${names.join(", ")})` : ""}, or a fanout group with --fanout.`);
  }
  const s = stages.stages.find((x) => x.name === sel.stage);
  if (!s) {
    throw new Error(`No stage "${sel.stage}" in autessa.stages.yaml. Known: ${stages.stages.map((x) => x.name).join(", ") || "none"}.`);
  }
  return [
    {
      stage: s.name,
      label: s.name,
      tenant: s.tenant,
      deployKeyEnv: s.deployKeyEnv,
      variables: { ...s.variables ?? {} },
      drift: s.permissions?.drift,
      ...typeof s.allowPhonePurchase === "boolean" ? { allowPhonePurchase: s.allowPhonePurchase } : {},
      ...s.limits?.maxTools ? { maxTools: s.limits.maxTools } : {}
    }
  ];
}

// src/harness/node.ts
init_cjs_shims();
var import_node_crypto2 = require("crypto");
var import_node_fs3 = require("fs");
var import_node_path3 = require("path");
var import_node_vm = __toESM(require("vm"), 1);

// src/build.ts
init_cjs_shims();
var import_node_crypto = require("crypto");
var import_node_fs2 = require("fs");
var import_node_path2 = require("path");
var import_node_child_process = require("child_process");
function runCommand(cmd, args2, cwd) {
  const r = process.platform === "win32" ? (0, import_node_child_process.spawnSync)([cmd, ...args2].map((a) => /^[\w@./:=-]+$/.test(a) ? a : `"${a.replace(/"/g, '\\"')}"`).join(" "), { cwd, stdio: "inherit", shell: true }) : (0, import_node_child_process.spawnSync)(cmd, args2, { cwd, stdio: "inherit" });
  if (r.status !== 0) throw new Error(`"${cmd} ${args2.join(" ")}" failed in ${cwd} (exit ${r.status}).`);
}

// src/harness/node.ts
function encodeBytes(bytes, encoding) {
  const e = encoding.toUpperCase();
  if (e === "BASE64") return bytes.toString("base64");
  if (e === "BASE64URL") return bytes.toString("base64url");
  return bytes.toString("hex");
}
var compiled = /* @__PURE__ */ new Map();
function scriptOf(source, filename) {
  const key = `${filename}\0${source}`;
  let s = compiled.get(key);
  if (!s) {
    s = new import_node_vm.default.Script(source, { filename });
    compiled.set(key, s);
  }
  return s;
}
var nodeHost = {
  runScript(prelude, source, filename, configJson, timeoutMs, bridge) {
    const context = import_node_vm.default.createContext({}, { codeGeneration: { strings: true, wasm: false }, microtaskMode: "afterEvaluate" });
    let script;
    try {
      script = scriptOf(source, filename);
    } catch (e) {
      return JSON.stringify({ ok: false, name: "SyntaxError", message: e.message, syntax: true });
    }
    try {
      const install = scriptOf(prelude, "prelude.js").runInContext(context);
      install(bridge, configJson);
      script.runInContext(context, { timeout: Math.max(1, timeoutMs) });
      return '{"ok":true}';
    } catch (e) {
      const err = e;
      if (err?.code === "ERR_SCRIPT_EXECUTION_TIMEOUT") return JSON.stringify({ ok: false, timedOut: true });
      if (err && typeof err === "object" && "message" in err) return JSON.stringify({ ok: false, name: String(err.name ?? "Error"), message: String(err.message) });
      return JSON.stringify({ ok: false, name: String(e), message: "" });
    }
  },
  parseScript(source) {
    try {
      new import_node_vm.default.Script(source);
      return "";
    } catch (e) {
      return e.message;
    }
  },
  hmac(algorithm, key, message, encoding) {
    return encodeBytes((0, import_node_crypto2.createHmac)(algorithm.toLowerCase().replace("-", ""), key).update(message).digest(), encoding);
  },
  sha256(message, encoding) {
    return encodeBytes((0, import_node_crypto2.createHash)("sha256").update(message).digest(), encoding);
  },
  encode(text, encoding) {
    return encodeBytes(Buffer.from(text, "utf8"), encoding);
  },
  timingSafeEqual(a, b) {
    const x = Buffer.from(a, "utf8");
    const y = Buffer.from(b, "utf8");
    const same2 = (0, import_node_crypto2.timingSafeEqual)((0, import_node_crypto2.createHash)("sha256").update(x).digest(), (0, import_node_crypto2.createHash)("sha256").update(y).digest());
    return same2 && x.length === y.length;
  },
  randomToken(length, alphabet) {
    const chars = Array.from(alphabet);
    let out = "";
    for (let i = 0; i < length; i++) out += chars[(0, import_node_crypto2.randomInt)(chars.length)];
    return out;
  },
  randomBytes(n, encoding) {
    return encodeBytes((0, import_node_crypto2.randomBytes)(n), encoding);
  },
  randomUUID() {
    return (0, import_node_crypto2.randomUUID)();
  }
};
var TableHandle = class {
  constructor(backend, name) {
    this.backend = backend;
    this.name = name;
  }
  backend;
  name;
  /** Adds rows directly, with no access checks. Returns them with their ids. */
  seed(...rows) {
    return this.backend.seed(this.name, rows);
  }
  rows(where = {}) {
    return this.backend.rows(this.name, where);
  }
  one(where = {}) {
    return this.rows(where)[0];
  }
  count(where = {}) {
    return this.rows(where).length;
  }
};
var Harness = class {
  constructor(backend) {
    this.backend = backend;
  }
  backend;
  table(name) {
    this.backend.table(name);
    return new TableHandle(this.backend, name);
  }
  /** Runs one tool. `as` is a project role, or `{role, user}`, `{anonymous: true}` or `{system: true}`. Default: the table owner. */
  run(tool, inputs = {}, opts = {}) {
    return this.backend.run(tool, inputs, opts);
  }
  /**
   * Sends one message to an agent and runs its turn: model turns from `agent` stubs (default) or, with
   * `{ models: 'autessa' }`, from Autessa's models; tool calls run here.
   */
  runAgent(agent, message, opts = {}) {
    return this.backend.runAgent(agent, message, opts);
  }
  /** Answer calls of `kind`, optionally only those matching `when`. The newest stub wins. */
  stub(kind, reply, when, times) {
    const s = { kind, ...when !== void 0 ? { when } : {}, ...times !== void 0 ? { times } : {}, ...typeof reply === "function" ? { fn: reply } : { reply } };
    this.backend.stub(s);
    return this;
  }
  llm(reply, when) {
    return this.stub("llm", reply, when);
  }
  agent(reply, when) {
    return this.stub("agent", reply, when);
  }
  http(when, reply) {
    return this.stub("http", reply, when);
  }
  tool(name, reply) {
    return this.stub("tool", reply, { tool: name });
  }
  sdk(path, reply) {
    return this.stub("sdk", reply, { path });
  }
  /**
   * The fake Bank accounts and Payments connectors: the company's connected banks, their accounts and
   * transactions, and who each connection is shared with (its owner, people, teams, apps or the company), as for
   * any connector. `bank.*`, `payments.*` and `connector.listConnectors()` in tools (and an app's bank and payments
   * calls in `autessa-cdk dev`) answer from it under the platform's connector rule.
   * Replaces what was there, transfers included; `reset()` empties it.
   */
  bank(fixture) {
    this.backend.setBank(fixture);
    return this;
  }
  /** Every recorded call, or just those of one kind: llm, agent, http, sms, email, tool, sdk, helper. */
  calls(kind) {
    return this.backend.calls(kind);
  }
  clock = {
    set: (iso) => this.backend.setClock(iso),
    advance: (by) => this.backend.advance(by),
    now: () => this.backend.isoNow()
  };
  /** Marks now as the point `changes()` compares against. */
  snapshot() {
    this.backend.snapshot();
  }
  /** What changed in each table since the last `snapshot()` (or since the start). */
  changes() {
    return this.backend.changes();
  }
  /** Empty tables, no stubs or calls, the default clock. */
  reset() {
    this.backend.reset();
  }
};

// src/harness/models.ts
function modelCredentials(opts = {}) {
  const env2 = opts.env ?? process.env;
  const baseUrl = (opts.baseUrl ?? env2["AUTESSA_BASE_URL"] ?? DEFAULT_BASE_URL).replace(/\/+$/, "");
  const headers = extraHeadersFromEnv(env2);
  const found = (apiKey, source) => ({ apiKey, baseUrl, source, ...Object.keys(headers).length ? { headers } : {} });
  if (env2["AUTESSA_API_KEY"]) return found(env2["AUTESSA_API_KEY"], "AUTESSA_API_KEY");
  let stageVar;
  if (opts.stage && opts.projectDir) {
    stageVar = resolveTargets(loadStages(opts.projectDir), { stage: opts.stage })[0]?.deployKeyEnv;
  }
  if (stageVar && env2[stageVar]) return found(env2[stageVar], stageVar);
  if (env2["AUTESSA_DEPLOY_KEY"]) return found(env2["AUTESSA_DEPLOY_KEY"], "AUTESSA_DEPLOY_KEY");
  return null;
}
function answerOf(e) {
  if (e instanceof AutessaError) return { status: e.status, body: { error: { code: e.code, message: e.message } } };
  return { status: 0, body: { error: { message: e?.message ?? String(e) } } };
}
var SYNC_SCRIPT = `
const chunks = [];
process.stdin.on('data', (c) => chunks.push(c)).on('end', async () => {
  const { url, key, body, headers } = JSON.parse(Buffer.concat(chunks).toString('utf8'));
  const out = (o) => process.stdout.write(JSON.stringify(o));
  try {
    const r = await fetch(url, { method: 'POST', headers: { ...headers, 'Content-Type': 'application/json', Authorization: key, 'Idempotency-Key': require('crypto').randomUUID() }, body: JSON.stringify(body) });
    const text = await r.text();
    let parsed = text;
    try { parsed = text ? JSON.parse(text) : {}; } catch {}
    out({ status: r.status, body: parsed });
  } catch (e) {
    out({ status: 0, body: { error: { message: String((e && e.message) || e) } } });
  }
});
`;
function syncModelTurn(creds, timeoutMs = 12e4) {
  const userAgent = new AutessaClient({ apiKey: creds.apiKey, feature: "local-agent" }).userAgent;
  const headers = mergeHeaders({ "User-Agent": userAgent }, creds.headers ?? {});
  return (request) => {
    try {
      const out = (0, import_node_child_process2.execFileSync)(process.execPath, ["-e", SYNC_SCRIPT], {
        input: JSON.stringify({ url: `${creds.baseUrl}${MODEL_TURN_PATH}`, key: creds.apiKey, body: request, headers }),
        timeout: timeoutMs,
        maxBuffer: 32 * 1024 * 1024,
        windowsHide: true
      });
      return JSON.parse(out.toString("utf8"));
    } catch (e) {
      return answerOf(e);
    }
  };
}
function hostWithModels(creds) {
  if (!creds) return nodeHost;
  const turn = syncModelTurn(creds);
  return { ...nodeHost, modelTurn: (json) => JSON.stringify(turn(JSON.parse(json))) };
}

// src/harness/dev.ts
init_cjs_shims();
var import_node_fs4 = require("fs");
var import_node_http = require("http");
var import_node_path4 = require("path");
var import_node_url2 = require("url");
var import_yaml2 = __toESM(require_dist(), 1);
var DEV_SEED_FILES = ["autessa.dev.ts", "autessa.dev.mts", "autessa.dev.js", "autessa.dev.mjs", "autessa.dev.yaml", "autessa.dev.yml"];
var TYPES = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript",
  ".mjs": "text/javascript",
  ".css": "text/css",
  ".json": "application/json",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".gif": "image/gif",
  ".webp": "image/webp",
  ".ico": "image/x-icon",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
  ".wasm": "application/wasm",
  ".map": "application/json",
  ".txt": "text/plain"
};
function npm(args2, cwd) {
  runCommand("npm", args2, cwd);
}
function loadKit() {
  const here = (0, import_node_path4.dirname)((0, import_node_url2.fileURLToPath)(importMetaUrl));
  const file = [(0, import_node_path4.join)(here, "app-kit.json"), (0, import_node_path4.join)(here, "..", "..", "kit", "app-kit.json")].find((f) => (0, import_node_fs4.existsSync)(f));
  if (!file) throw new Error("The Autessa app kit (app-kit.json) is missing from this install.");
  return JSON.parse((0, import_node_fs4.readFileSync)(file, "utf8"));
}
function isDevLibrary(library) {
  if ((0, import_node_fs4.existsSync)((0, import_node_path4.join)(library, DEV_LIBRARY_MARKER))) return true;
  const index = (0, import_node_path4.join)(library, "services", "index.ts");
  return (0, import_node_fs4.existsSync)(index) && /^\/\/ Written by autessa(-cdk)? dev/.test((0, import_node_fs4.readFileSync)(index, "utf8"));
}
function prepareApp(projectDir, app, opts) {
  const dir = (0, import_node_path4.resolve)(projectDir, app.dir);
  const pkgPath = (0, import_node_path4.join)(dir, "package.json");
  if (!(0, import_node_fs4.existsSync)(pkgPath)) return app.outDir ? (0, import_node_path4.join)(dir, app.outDir) : dir;
  const library = (0, import_node_path4.join)(dir, "src", "autessa");
  if ((0, import_node_fs4.existsSync)((0, import_node_path4.join)(dir, "src")) && (!(0, import_node_fs4.existsSync)(library) || isDevLibrary(library))) {
    (0, import_node_fs4.rmSync)(library, { recursive: true, force: true });
    for (const [rel, text] of Object.entries(devLibrary(loadKit()))) {
      const file = (0, import_node_path4.join)(library, rel);
      (0, import_node_fs4.mkdirSync)((0, import_node_path4.dirname)(file), { recursive: true });
      (0, import_node_fs4.writeFileSync)(file, text);
    }
    (0, import_node_fs4.writeFileSync)((0, import_node_path4.join)(library, DEV_LIBRARY_MARKER), "");
    opts.log?.(`  ${app.logicalId}: wrote the app kit to src/autessa for the local build (never uploaded)`);
  }
  const out = (0, import_node_path4.join)(dir, app.outDir ?? "dist");
  if (!opts.skipBuild) {
    const pkg = JSON.parse((0, import_node_fs4.readFileSync)(pkgPath, "utf8"));
    if (pkg.scripts?.["build"]) {
      if (!(0, import_node_fs4.existsSync)((0, import_node_path4.join)(dir, "node_modules"))) {
        opts.log?.(`  ${app.logicalId}: installing dependencies`);
        npm(["install", "--no-audit", "--no-fund"], dir);
      }
      opts.log?.(`  ${app.logicalId}: building`);
      npm(["run", "build"], dir);
    }
  }
  if (!(0, import_node_fs4.existsSync)(out)) throw new Error(`App ${app.logicalId}: nothing to serve at ${out}. Build it first.`);
  return out;
}
async function applySeed(projectDir, h) {
  const file = DEV_SEED_FILES.map((f) => (0, import_node_path4.join)(projectDir, f)).find((p) => (0, import_node_fs4.existsSync)(p));
  const defaults = defaultActors(h.backend);
  if (!file) return defaults;
  if (/\.ya?ml$/.test(file)) return applyDevDoc(h.backend, (0, import_yaml2.parse)((0, import_node_fs4.readFileSync)(file, "utf8")) ?? {});
  const mod = await importConfigFile(file, projectDir);
  const seed = typeof mod === "function" ? mod : mod.default;
  if (typeof seed !== "function") throw new Error(`${file} must export a function as its default export: (harness) => ({ actors }).`);
  return (await seed(h))?.actors ?? defaults;
}
function serveFile(root, urlPath) {
  const rel = (0, import_node_path4.normalize)(decodeURIComponent(urlPath)).replace(/^[\\/]+/, "");
  const file = (0, import_node_path4.resolve)(root, rel);
  if (file !== root && !file.startsWith(root + import_node_path4.sep)) return null;
  if (!(0, import_node_fs4.existsSync)(file) || !(0, import_node_fs4.statSync)(file).isFile()) return null;
  return { bytes: (0, import_node_fs4.readFileSync)(file), type: TYPES[(0, import_node_path4.extname)(file).toLowerCase()] ?? "application/octet-stream" };
}
function serveApp(backend, state, root, port) {
  const server = (0, import_node_http.createServer)((req, res) => {
    const chunks = [];
    req.on("data", (c) => chunks.push(c));
    req.on("end", () => {
      const path = (req.url ?? "/").split("?")[0];
      try {
        const reply = handleHttp(backend, state, req.method ?? "GET", path, Buffer.concat(chunks).toString("utf8"));
        if (reply) {
          res.writeHead(reply.status, { "Content-Type": "application/json" });
          res.end(JSON.stringify(reply.body));
          return;
        }
        const asset = path === "/" ? null : serveFile(root, path);
        if (asset && !path.endsWith(".html")) {
          res.writeHead(200, { "Content-Type": asset.type });
          res.end(asset.bytes);
          return;
        }
        if ((0, import_node_path4.extname)(path) && !path.endsWith(".html")) {
          res.writeHead(404);
          res.end();
          return;
        }
        const html = (0, import_node_fs4.readFileSync)((0, import_node_path4.join)(root, "index.html"), "utf8");
        res.writeHead(200, { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" });
        res.end(withDevBar(html));
      } catch (e) {
        res.writeHead(500, { "Content-Type": "application/json" });
        res.end(JSON.stringify({ errors: [e.message] }));
      }
    });
  });
  return new Promise((ok, fail) => {
    server.once("error", fail);
    server.listen(port, "127.0.0.1", () => ok(server));
  });
}
async function serveProject(input, apps, opts) {
  const projectDir = opts.projectDir;
  const hasAgents = (input.manifest.resources?.agents ?? []).length > 0;
  const creds = modelCredentials({ env: opts.env ?? process.env, projectDir, ...opts.stage ? { stage: opts.stage } : {} });
  const models = opts.models ?? input.models ?? (creds ? "autessa" : "stub");
  if (hasAgents && models === "autessa" && creds) opts.log?.(`  agents: on Autessa's models (key from ${creds.source})`);
  if (hasAgents && !creds) opts.log?.("  agents: stubbed replies. Set AUTESSA_API_KEY to run them on Autessa's models.");
  else if (hasAgents && models === "stub") opts.log?.("  agents: stubbed replies");
  const backend = new Backend({ ...input, lenientStubs: true, models: creds ? models : "stub" }, hostWithModels(creds));
  const harness = new Harness(backend);
  const actors = await applySeed(projectDir, harness);
  const seeded = backend.store.dump();
  const seededClock = backend.now();
  backend.snapshot();
  const wanted = apps.filter((a) => !opts.apps?.length || opts.apps.includes(a.logicalId));
  if (!wanted.length) throw new Error("This project has no apps to serve.");
  const first = opts.port ?? 5400;
  const running = [];
  for (let i = 0; i < wanted.length; i++) {
    const app = wanted[i];
    const root = (0, import_node_path4.resolve)(prepareApp(projectDir, app, opts));
    const appActors = actors.filter((a) => !a.apps || a.apps.includes(app.logicalId));
    const state = {
      actors: appActors,
      actorId: appActors[0]?.id ?? "",
      reset: () => {
        backend.store.restore(seeded);
        backend.setClock(seededClock);
        backend.clearCalls();
      }
    };
    const port = first + i;
    const server = await serveApp(backend, state, root, port);
    running.push({ logicalId: app.logicalId, url: `http://localhost:${port}/`, port, server });
    opts.log?.(`  ${app.logicalId}: http://localhost:${port}/`);
  }
  return {
    harness,
    apps: running,
    close: () => Promise.all(running.map((a) => new Promise((ok) => a.server.close(() => ok())))).then(() => void 0)
  };
}

// src/harness/runner.ts
var buffer = Buffer.alloc(65536);
var pending = "";
function readLine() {
  for (; ; ) {
    const at = pending.indexOf("\n");
    if (at >= 0) {
      const line = pending.slice(0, at);
      pending = pending.slice(at + 1);
      return line;
    }
    let n = 0;
    try {
      n = (0, import_node_fs5.readSync)(0, buffer, 0, buffer.length, null);
    } catch (e) {
      const code = e.code;
      if (code === "EAGAIN") continue;
      if (code === "EOF") return null;
      throw e;
    }
    if (n === 0) return null;
    pending += buffer.toString("utf8", 0, n);
  }
}
function send(o) {
  const bytes = Buffer.from(`${JSON.stringify(o)}
`, "utf8");
  for (let at = 0; at < bytes.length; ) {
    try {
      at += (0, import_node_fs5.writeSync)(1, bytes, at);
    } catch (e) {
      if (e.code !== "EAGAIN") throw e;
    }
  }
}
function session() {
  const first = readLine();
  if (first === null) return;
  const host = {
    ...hostWithModels(modelCredentials({ env: process.env })),
    callback(id, requestJson) {
      send({ callback: id, request: JSON.parse(requestJson) });
      const line = readLine();
      if (line === null) throw new Error("The host went away.");
      return JSON.stringify(JSON.parse(line).reply ?? null);
    }
  };
  const s = new Session(JSON.parse(first), host);
  send({ ready: true });
  for (let line = readLine(); line !== null; line = readLine()) {
    const { method, args: args2 } = JSON.parse(line);
    send(JSON.parse(s.call(method, JSON.stringify(args2 ?? []))));
  }
}
async function dev(file) {
  const spec = JSON.parse((0, import_node_fs5.readFileSync)(file, "utf8"));
  const server = await serveProject(spec.input, spec.apps, {
    projectDir: spec.projectDir,
    log: (l) => process.stdout.write(`${l}
`),
    ...spec.port !== void 0 ? { port: spec.port } : {},
    ...spec.skipBuild ? { skipBuild: true } : {},
    ...spec.only ? { apps: spec.only } : {}
  });
  process.stdout.write(`Serving ${server.apps.length} app(s) on a fake Autessa. Press Ctrl+C to stop.
`);
}
var [command, arg] = process.argv.slice(2);
if (command === "session") {
  session();
} else if (command === "dev" && arg) {
  dev(arg).catch((e) => {
    process.stderr.write(`Error: ${e.message}
`);
    process.exitCode = 1;
  });
} else {
  process.stderr.write("Usage: harness-runner session | dev <file>\n");
  process.exitCode = 2;
}
